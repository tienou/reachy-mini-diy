"""Reconnaissance locale du micro sur Linux, macOS ou Windows."""
import json
import os
import sys
from pathlib import Path


from speech_languages import interpret, model_path


def main(language="fr"):
    dossier = model_path(language)
    if not any((dossier / file).is_file() for file in ("am/final.mdl", "final.mdl")):
        raise ValueError(f"Missing offline model: {language}")
    try:
        import sounddevice as sd
        import vosk
    except ImportError as exc:
        raise RuntimeError("Installe les modules Python vosk et sounddevice pour utiliser le micro.") from exc
    vosk.SetLogLevel(-1)
    frequence = int(sd.query_devices(kind="input")["default_samplerate"])
    rec = vosk.KaldiRecognizer(vosk.Model(str(dossier)), frequence)
    with sd.RawInputStream(samplerate=frequence, channels=1, dtype="int16") as entree:
        print("PRET", flush=True)
        while True:
            bloc, _ = entree.read(frequence // 10)
            if rec.AcceptWaveform(bytes(bloc)):
                command = interpret(json.loads(rec.Result())["text"], language)
                if command:
                    print(command, flush=True)


if __name__ == "__main__":
    try:
        main(sys.argv[1] if len(sys.argv)>1 else "fr")
    except Exception as exc:
        sys.exit(str(exc))
