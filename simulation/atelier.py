"""Interface locale de Reachy. Lancer avec python simulation/atelier.py."""
import argparse
import io
import json
import math
import os
import sys
import queue
import threading
from pathlib import Path
import time
import webbrowser
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import mujoco as mj
import numpy as np
from PIL import Image

from gestes import HERE, camera
from voix import MouvementVocal, microphone
from speech_languages import COMMANDS, model_path


VUES = {"face": 180, "trois-quarts": 145, "profil": 95}
ACTIONS = {"OUI", "DODO", "REVEIL", "MICRO_ON", "MICRO_OFF", *VUES}
ACTIONS.update("LANG_" + lang for lang in COMMANDS)
FICHIERS = {"/": ("index.html", "text/html; charset=utf-8"),
            "/atelier.css": ("atelier.css", "text/css"), "/atelier.js": ("atelier.js", "text/javascript"),
            "/pico.js": ("pico/pico.js", "text/javascript"),
            "/facefinder": ("pico/facefinder", "application/octet-stream"),
            "/i18n.js": ("i18n.js", "text/javascript")}


class Atelier:
    def __init__(self):
        self.commandes = queue.Queue(maxsize=32)
        self.image = b""
        self.etat = b"{}"
        self.micro = None
        self.erreur_micro = ""
        self.vue = "trois-quarts"
        self.stop = threading.Event()
        self.lang = "fr"
        self.preferences = Path(os.environ["REACHY_PREFERENCES"]) if os.getenv("REACHY_PREFERENCES") else None
        if self.preferences and self.preferences.is_file():
            saved = self.preferences.read_text(encoding="utf-8").strip()
            if saved in COMMANDS:
                self.lang = saved
        self.verrou_visage = threading.Lock()
        self.generation = 0
        self.eveille = True
        self.visage = None
        self.dernier_visage = 0.

    def recevoir_visage(self, generation, position):
        with self.verrou_visage:
            if self.eveille and generation == self.generation:
                self.visage = position
                self.dernier_visage = time.monotonic()

    def cible_fraiche(self):
        with self.verrou_visage:
            if time.monotonic() - self.dernier_visage < .65:
                return self.visage

    def autoriser_suivi(self, eveille):
        with self.verrou_visage:
            if self.eveille != eveille:
                self.eveille = eveille
                self.generation += 1
                self.visage = None

    def ecoute(self, active, pile):
        if self.micro:
            self.micro = None
            pile.close()
        if active:
            try:
                self.micro = pile.enter_context(microphone(self.lang))
                self.erreur_micro = ""
            except (OSError, RuntimeError) as exc:
                self.erreur_micro = str(exc)[:240]

    def animer(self, pret):
        m = mj.MjModel.from_xml_path(str(HERE / "reachy_105.xml"))
        d = mj.MjData(m)
        mj.mj_forward(m, d)
        mouvement = MouvementVocal(m, d)
        cam = mj.MjvCamera()
        camera(cam)
        cam.lookat[:] = [0, 0, .184]
        cam.distance, cam.elevation = .72, -6
        m.vis.global_.offwidth, m.vis.global_.offheight = 900, 500
        with mj.Renderer(m, height=500, width=900) as rendu, ExitStack() as audio:
            echeance = time.monotonic()
            prochain_rendu = echeance
            while not self.stop.is_set():
                try:
                    demande = self.commandes.get_nowait()
                except queue.Empty:
                    demande = None
                if demande in VUES:
                    self.vue = demande
                elif demande and demande.startswith("LANG_") and demande[5:] != self.lang:
                    self.lang = demande[5:]
                    if self.preferences:
                        self.preferences.parent.mkdir(parents=True, exist_ok=True)
                        self.preferences.write_text(self.lang, encoding="utf-8")
                    if self.micro:
                        self.ecoute(True, audio)
                elif demande in ("MICRO_ON", "MICRO_OFF"):
                    self.ecoute(demande == "MICRO_ON", audio)
                if self.micro and self.micro[1].poll() is not None:
                    self.ecoute(False, audio)
                    self.erreur_micro = "Le microphone s’est déconnecté."
                if self.micro and demande is None:
                    try:
                        demande = self.micro[0].get_nowait()
                    except queue.Empty:
                        pass
                mouvement.avancer(m, d, demande, self.cible_fraiche())
                self.autoriser_suivi(mouvement.etat == "éveillé")
                if time.monotonic() >= prochain_rendu:
                    cam.azimuth = VUES[self.vue]
                    rendu.update_scene(d, camera=cam)
                    image = io.BytesIO()
                    Image.fromarray(rendu.render()).save(image, format="JPEG", quality=83)
                    self.image = image.getvalue()
                    roll, pitch, yaw = mouvement.robot.pose(d)
                    self.etat = json.dumps(dict(
                        mode=mouvement.etat, pose=[round(v, 1) for v in (pitch, roll, yaw)],
                        contacts=mouvement.contacts_porteurs(d), couple=round(float(max(abs(d.actuator_force))), 3),
                        actifs=0 if m.opt.disableactuator & 1 else m.nu, vue=self.vue,
                        lang=self.lang, micro=bool(self.micro), microPossible=model_path(self.lang).is_dir() or (self.lang=="fr" and sys.platform=="win32"),
                        erreurMicro=self.erreur_micro, version=mj.__version__, suiviGeneration=self.generation
                    )).encode()
                    if pret:
                        pret()
                        pret = None
                    prochain_rendu = time.monotonic() + .06
                echeance = max(echeance + .02, time.monotonic())
                time.sleep(max(0, echeance-time.monotonic()))


def gestionnaire(atelier):
    class Page(BaseHTTPRequestHandler):
        def repondre(self, code, contenu=b"", type_mime="text/plain"):
            self.send_response(code)
            self.send_header("Content-Type", type_mime)
            self.send_header("Content-Length", str(len(contenu)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                self.wfile.write(contenu)
            except (ConnectionResetError, BrokenPipeError):
                pass

        def do_GET(self):
            route = self.path.partition("?")[0]
            if route in FICHIERS:
                fichier, mime = FICHIERS[route]
                self.repondre(200, (HERE/"atelier"/fichier).read_bytes(), mime)
            elif route == "/etat":
                self.repondre(200, atelier.etat, "application/json")
            elif route == "/scene.jpg":
                self.repondre(200, atelier.image, "image/jpeg")
            else:
                self.repondre(404)

        def do_POST(self):
            origine = f"http://127.0.0.1:{self.server.server_port}"
            if self.headers.get("Origin") != origine:
                return self.repondre(403)
            if self.path == "/visage" and self.headers.get("Content-Type") == "application/json":
                longueur = self.headers.get("Content-Length", "")
                if not longueur.isdecimal() or not 1 <= int(longueur) <= 160:
                    return self.repondre(400)
                try:
                    signal = json.loads(self.rfile.read(int(longueur)))
                    generation, position = signal["generation"], signal["position"]
                    if type(generation) is not int or (position is not None and
                            (not isinstance(position, list) or len(position) != 2 or
                             not all(type(v) in (float, int) and math.isfinite(v) and abs(v) <= 1 for v in position))):
                        raise ValueError
                except (ValueError, KeyError, TypeError):
                    return self.repondre(400)
                atelier.recevoir_visage(generation, position)
                return self.repondre(204)
            if self.path != "/commander" or self.headers.get("Content-Type") != "text/plain;charset=UTF-8":
                return self.repondre(403)
            longueur = self.headers.get("Content-Length", "")
            if not longueur.isdecimal() or not 1 <= int(longueur) <= 32:
                return self.repondre(400)
            action = self.rfile.read(int(longueur)).decode("ascii", "replace")
            if action not in ACTIONS:
                return self.repondre(400)
            try:
                atelier.commandes.put_nowait(action)
            except queue.Full:
                return self.repondre(429)
            self.repondre(204)

        def log_message(self, *args):
            pass
    return Page


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--sans-navigateur", action="store_true")
    parser.add_argument("--desktop", action="store_true")
    parser.add_argument("--listen", choices=COMMANDS)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.listen:
        from ecouter_vosk import main as listen
        try:
            listen(args.listen)
        except Exception as exc:
            sys.exit(str(exc))
        return
    if args.self_test:
        import vosk
        import sounddevice
        from speech_languages import interpret
        model = mj.MjModel.from_xml_path(str(HERE / "reachy_105.xml"))
        assert model.nu == 9
        for language, words in COMMANDS.items():
            assert [interpret(group[0], language) for group in words] == ["OUI", "DODO", "REVEIL"]
            rec = vosk.KaldiRecognizer(vosk.Model(str(model_path(language))),16000)
            rec.AcceptWaveform(bytes(32000))
            del rec
        print("7 offline models and 9 servos OK", flush=True)
        return
    atelier = Atelier()
    if args.desktop:
        def watch_parent():
            sys.stdin.buffer.read()
            atelier.stop.set()
        threading.Thread(target=watch_parent, daemon=True).start()
    with ThreadingHTTPServer(("127.0.0.1", args.port), gestionnaire(atelier)) as serveur:
        url = f"http://127.0.0.1:{serveur.server_port}/"
        def pret():
            threading.Thread(target=serveur.serve_forever, daemon=True).start()
            print(url, flush=True)
            if not args.sans_navigateur:
                webbrowser.open(url)
        try:
            atelier.animer(pret)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
