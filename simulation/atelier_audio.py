"""Local microphone capture. The audio thread never blocks the physics loop."""
import json
import queue
import sys
import threading

from speech_languages import COMMANDS, interpret, model_path, normalize


class Listening:
    def __init__(self, language, session):
        self.session = session
        self.ready = False
        self.error = ""
        self.audio = queue.Queue(maxsize=12)
        self.commands = queue.SimpleQueue()
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.run, args=(language,), daemon=True)
        self.thread.start()

    def run(self, language):
        try:
            if not model_path(language).is_dir() and language == "fr" and sys.platform == "win32" and not getattr(sys, "frozen", False):
                from voix import microphone
                with microphone() as (commands, process):
                    self.ready = True
                    while not self.stop.wait(.05):
                        if process.poll() is not None:
                            raise RuntimeError("Microphone déconnecté.")
                        if not commands.empty():
                            self.commands.put(commands.get())
                return
            import vosk
            vosk.SetLogLevel(-1)
            model = vosk.Model(str(model_path(language)))
            if language == "fr":
                phrases = [normalize(word) for group in COMMANDS[language] for word in group]
                recognizer = vosk.KaldiRecognizer(model, 16000, json.dumps([*phrases, "[unk]"], ensure_ascii=False))
            else:
                recognizer = vosk.KaldiRecognizer(model, 16000)
            self.ready = True
            while not self.stop.is_set():
                try:
                    samples = self.audio.get(timeout=.25)
                except queue.Empty:
                    continue
                if recognizer.AcceptWaveform(samples):
                    command = interpret(json.loads(recognizer.Result())["text"], language)
                    if command:
                        self.commands.put(command)
        except Exception as exc:
            self.error = str(exc)[:220] or type(exc).__name__
        finally:
            self.ready = False
