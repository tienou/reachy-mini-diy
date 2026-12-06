"""Interface locale de Reachy. Lancer avec python simulation/atelier.py."""
import argparse
import io
import json
import math
import os
import sys
import queue
import re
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
from voix import MouvementVocal
from speech_languages import COMMANDS, model_path
from atelier_audio import Listening
from emotions import EMOTIONS, CATALOGUE
from apercu_pollen import ApercuPollen
from vue_electronique import VueElectronique
from conversation import repliquer, ErreurVoix
from coffre_voix import coffre


VUES = {"face": 180, "trois-quarts": 145, "profil": 95}


def orienter_scene(scene, centre, angles):
    """Orbite autour de la cible, y compris au-delà des pôles et en roulis."""
    az, el, roulis = np.radians(angles)
    avant = np.array([np.cos(az)*np.cos(el), np.sin(az)*np.cos(el), np.sin(el)])
    droite = np.array([np.sin(az), -np.cos(az), 0.])
    haut = np.cross(droite, avant)*np.cos(roulis) + droite*np.sin(roulis)
    droite = np.cross(avant, haut)
    for oeil in scene.camera:
        # Conserver la distance et l'écart interoculaire calculés par MuJoCo.
        original = np.cross(oeil.forward, oeil.up)
        delta = oeil.pos - centre
        oeil.pos[:] = centre + avant*np.dot(delta, oeil.forward) + droite*np.dot(delta, original)
        oeil.forward[:] = avant
        oeil.up[:] = haut
ACTIONS = {"OUI", "DODO", "REVEIL", "MICRO_ON", "MICRO_OFF", *VUES, *EMOTIONS}
ACTIONS.update("LANG_" + lang for lang in COMMANDS)
ACTIONS.update(("MODELE_POLLEN", "MODELE_ATELIER", "FAISCEAU_ON", "FAISCEAU_OFF"))
ACTIONS.update(("ELECTRONIQUE_ON", "ELECTRONIQUE_OFF"))
FICHIERS = {"/": ("index.html", "text/html; charset=utf-8"),
            "/atelier.css": ("atelier.css", "text/css"), "/atelier.js": ("atelier.js", "text/javascript"),
            "/pico.js": ("pico/pico.js", "text/javascript"),
            "/facefinder": ("pico/facefinder", "application/octet-stream"),
            "/i18n.js": ("i18n.js", "text/javascript"),
            "/pcm.js": ("pcm.js", "text/javascript")}
FICHIERS["/emotions.json"] = ("emotions/catalogue.json", "application/json")
for nom, mime in {
    "ort.wasm.min.js":"text/javascript", "bundle.min.js":"text/javascript", "vad.worklet.bundle.min.js":"text/javascript",
    "ort-wasm-simd-threaded.mjs":"text/javascript", "ort-wasm-simd-threaded.wasm":"application/wasm",
    "silero_vad_v5.onnx":"application/octet-stream"
}.items():
    FICHIERS["/vad/" + nom] = ("vad/" + nom, mime)
FICHIERS["/conversation.js"] = ("conversation.js", "text/javascript")
FICHIERS["/conversation-reachy.mp4"] = ("conversation-reachy.mp4", "video/mp4")
for nom in ("curieux","compris","dodo"):
    FICHIERS["/signature-" + nom + ".wav"] = ("emotions/signature-" + nom + ".wav", "audio/wav")
accents = json.loads((HERE/"atelier/emotions/accents/catalogue.json").read_text(encoding="utf-8"))
FICHIERS["/accents.json"] = ("emotions/accents/catalogue.json", "application/json")
for groupe in accents.values():
    for nom in groupe:
        FICHIERS[f"/accents/{nom}.wav"] = (f"emotions/accents/{nom}.wav", "audio/wav")
for row in CATALOGUE:
    if row["audio"]:
        path = "emotions/" + row["file"] + ".ogg"
        FICHIERS["/" + path] = (path, "audio/ogg")


class Atelier:
    def __init__(self):
        self.commandes = queue.Queue(maxsize=32)
        self.image = b""
        self.etat = b"{}"
        self.micro = None
        self.erreur_micro = ""
        self.point_de_vue = ("trois-quarts", (145., -12., 0.))
        self.zoom = 100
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

    def ecoute(self, session):
        if self.micro:
            self.micro.stop.set()
            self.micro = None
        self.erreur_micro = ""
        if session:
            self.micro = Listening(self.lang, session)

    def animer(self, pret):
        m = mj.MjModel.from_xml_path(str(HERE / "reachy_fermeture.xml"))
        d = mj.MjData(m)
        mj.mj_forward(m, d)
        mouvement = MouvementVocal(m, d)
        classique = m, d
        apercu = ApercuPollen()
        pollen = True
        faisceau = False
        electronique = False
        implantation = VueElectronique(apercu.modele)
        m, d = apercu.modele, apercu.donnees
        self.point_de_vue = ("face", (VUES["face"], 0., 0.))
        cam = mj.MjvCamera()
        camera(cam)
        cam.lookat[:] = [0, 0, .16]
        cam.distance, cam.elevation = .64, -12
        width, height = 1728, 1152
        m.vis.global_.offwidth, m.vis.global_.offheight = width, height
        with ExitStack() as cleanup, ExitStack() as graphics:
            rendu = graphics.enter_context(mj.Renderer(m, height=height, width=width))
            cleanup.callback(self.ecoute, False)
            echeance = time.monotonic()
            prochain_rendu = echeance
            while not self.stop.is_set():
                try:
                    demande = self.commandes.get_nowait()
                except queue.Empty:
                    demande = None
                if demande in ("MODELE_POLLEN","MODELE_ATELIER"):
                    pollen = demande == "MODELE_POLLEN"
                    m, d = (apercu.modele, apercu.donnees) if pollen else classique
                    if pollen:
                        self.point_de_vue = ("face", (VUES["face"], 0., 0.))
                    cam.lookat[2] = .16 if pollen else .20
                    graphics.close()
                    m.vis.global_.offwidth, m.vis.global_.offheight = width, height
                    rendu = graphics.enter_context(mj.Renderer(m, height=height, width=width))
                elif demande in ("FAISCEAU_ON", "FAISCEAU_OFF") and pollen:
                    faisceau = demande == "FAISCEAU_ON"
                elif demande in ("ELECTRONIQUE_ON", "ELECTRONIQUE_OFF") and pollen:
                    electronique = demande == "ELECTRONIQUE_ON"
                elif demande and demande.startswith("VIEW_"):
                    w, h = map(int, demande[5:].split("x"))
                    if (w, h) != (width, height):
                        graphics.close()
                        width, height = w, h
                        m.vis.global_.offwidth, m.vis.global_.offheight = w, h
                        rendu = graphics.enter_context(mj.Renderer(m, height=h, width=w))
                elif demande and demande.startswith("LANG_") and demande[5:] != self.lang:
                    self.lang = demande[5:]
                    if self.preferences:
                        self.preferences.parent.mkdir(parents=True, exist_ok=True)
                        self.preferences.write_text(self.lang, encoding="utf-8")
                    if self.micro:
                        self.ecoute(self.micro.session)
                elif demande and demande.startswith("MICRO_ON_"):
                    self.ecoute(demande[9:])
                elif demande in ("MICRO_ON", "MICRO_OFF"):
                    self.ecoute("native" if demande == "MICRO_ON" else None)
                if self.micro and self.micro.error:
                    self.erreur_micro = self.micro.error
                    self.micro = None
                if self.micro and demande is None:
                    try:
                        demande = self.micro.commands.get_nowait()
                    except queue.Empty:
                        pass
                if pollen:
                    apercu.avancer(demande)
                    mode = apercu.etat
                else:
                    mouvement.avancer(m, d, demande, self.cible_fraiche())
                    mode = mouvement.etat
                self.autoriser_suivi(not pollen and mode == "éveillé")
                if time.monotonic() >= prochain_rendu:
                    vue, angles = self.point_de_vue
                    zoom = self.zoom
                    cam.distance = .64 * 100 / zoom
                    cam.azimuth = VUES["trois-quarts"]
                    rendu.update_scene(d, camera=cam)
                    if pollen and faisceau:
                        apercu.afficher_faisceau(rendu.scene)
                    if pollen and electronique:
                        implantation.eclairer(rendu.scene)
                    orienter_scene(rendu.scene, cam.lookat, angles)
                    rendu.scene.flags[mj.mjtRndFlag.mjRND_HAZE] = 0
                    image = io.BytesIO()
                    trame = Image.fromarray(rendu.render())
                    if pollen and electronique:
                        implantation.annoter(trame, rendu.scene, d, self.lang)
                    trame.save(image, format="JPEG", quality=94, subsampling=0)
                    self.image = image.getvalue()
                    if pollen:
                        mesures = dict.fromkeys(("pose", "contacts", "chargesAppuisN", "couple", "actifs"))
                    else:
                        roll, pitch, yaw = mouvement.robot.pose(d)
                        charges = mouvement.charges_appuis(d)
                        mesures = dict(pose=[round(v, 1) for v in (pitch, roll, yaw)],
                                       contacts=sum(charge > .02 for charge in charges),
                                       chargesAppuisN=[round(charge, 3) for charge in charges],
                                       couple=round(float(max(abs(d.actuator_force))), 3),
                                       actifs=0 if m.opt.disableactuator & 1 else m.nu)
                    self.etat = json.dumps(dict(
                        pollen=pollen, faisceau=pollen and faisceau, electronique=pollen and electronique, mode=mode,
                        tempsEmotion=round(apercu.temps_expression if pollen else d.time-mouvement.debut, 2) if mode in EMOTIONS else None,
                        **mesures, vue=vue, anglesVue=angles, zoom=zoom,
                        lang=self.lang, micro=bool(self.micro and self.micro.ready), microStarting=bool(self.micro and not self.micro.ready),
                        audioSession=self.micro.session if self.micro else None, browserAudio=model_path(self.lang).is_dir(),
                        microPossible=model_path(self.lang).is_dir() or (self.lang=="fr" and sys.platform=="win32"),
                        erreurMicro=self.erreur_micro, version=mj.__version__, suiviGeneration=self.generation
                    )).encode()
                    if pret:
                        pret()
                        pret = None
                    prochain_rendu = time.monotonic() + .06
                echeance = max(echeance + .02, time.monotonic())
                time.sleep(max(0, echeance-time.monotonic()))


def gestionnaire(atelier):
    parole = threading.Lock()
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
            if self.path == "/coffre-voix" and self.headers.get_content_type() == "application/json":
                longueur = self.headers.get("Content-Length", "")
                if not longueur.isdecimal() or not 1 <= int(longueur) <= 1024:
                    return self.repondre(413)
                try:
                    params = json.loads(self.rfile.read(int(longueur)))
                    if not isinstance(params, dict) or params.get("action") not in ("statut","enregistrer","oublier"):
                        return self.repondre(400)
                    statut = coffre(params["action"], params["provider"], params.get("key"))
                    return self.repondre(200, json.dumps(statut).encode(), "application/json")
                except ErreurVoix as exc:
                    return self.repondre(422, str(exc).encode(), "text/plain; charset=utf-8")
                except (TypeError, ValueError, KeyError):
                    return self.repondre(400)
            if self.path == "/conversation" and self.headers.get_content_type() == "application/json":
                longueur = self.headers.get("Content-Length", "")
                if not longueur.isdecimal() or not 1 <= int(longueur) <= 3_400_000:
                    return self.repondre(413)
                if not parole.acquire(blocking=False):
                    return self.repondre(429, "Une réponse est déjà en cours.".encode())
                try:
                    params = json.loads(self.rfile.read(int(longueur)))
                    if not isinstance(params, dict):
                        raise ValueError
                    if params.get("saved") is True and not params.get("key") and params.get("provider") in ("openai","gemini"):
                        params["key"] = coffre("utiliser", params["provider"]) or ""
                    resultat = repliquer(params)
                    return self.repondre(200, json.dumps(resultat).encode(), "application/json")
                except ErreurVoix as exc:
                    return self.repondre(422, str(exc).encode(), "text/plain; charset=utf-8")
                except (TypeError, ValueError, KeyError):
                    return self.repondre(400)
                finally:
                    parole.release()
            if self.path.startswith("/audio/") and self.headers.get_content_type() == "application/octet-stream":
                mic = atelier.micro
                if not mic or self.path != "/audio/" + mic.session:
                    return self.repondre(409)
                length = self.headers.get("Content-Length", "")
                if not length.isdecimal() or not 2 <= int(length) <= 8192 or int(length) % 2:
                    return self.repondre(400)
                try:
                    mic.audio.put_nowait(self.rfile.read(int(length)))
                except queue.Full:
                    return self.repondre(429)
                return self.repondre(204)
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
            if self.path != "/commander" or self.headers.get_content_type() != "text/plain":
                return self.repondre(403)
            longueur = self.headers.get("Content-Length", "")
            if not longueur.isdecimal() or not 1 <= int(longueur) <= 32:
                return self.repondre(400)
            action = self.rfile.read(int(longueur)).decode("ascii", "replace")
            zoom = re.fullmatch(r"ZOOM_(\d{2,3})", action)
            if zoom and 50 <= int(zoom[1]) <= 300:
                atelier.zoom = int(zoom[1])
                return self.repondre(204)
            if action in VUES:
                atelier.point_de_vue = (action, (VUES[action], -12., 0.))
                return self.repondre(204)
            orbite = re.fullmatch(r"ORB_(-?\d{1,3}),(-?\d{1,3}),(-?\d{1,3})", action)
            if orbite and all(abs(int(n)) <= 360 for n in orbite.groups()):
                atelier.point_de_vue = ("libre", tuple(map(int, orbite.groups())))
                return self.repondre(204)
            size = re.fullmatch(r"VIEW_(\d{2,4})x(\d{2,4})", action)
            viewport = size and 128 <= int(size[1]) <= 2048 and 128 <= int(size[2]) <= 1440 and int(size[1])*int(size[2]) <= 2400000
            if action not in ACTIONS and not viewport and not re.fullmatch("MICRO_ON_[0-9a-f]{16}", action):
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
        for route in ("/vad/silero_vad_v5.onnx", "/vad/ort-wasm-simd-threaded.wasm", "/vad/vad.worklet.bundle.min.js"):
            fichier, _ = FICHIERS[route]
            assert (HERE/"atelier"/fichier).stat().st_size > 0
        if sys.platform == "win32":
            from keyring.backends.Windows import WinVaultKeyring
            from uuid import uuid4
            # Lire une entrée aléatoire pour tester les bibliothèques du binaire figé.
            assert WinVaultKeyring().get_password("Atelier Reachy test " + uuid4().hex, "probe") is None
        apercu = ApercuPollen()
        apercu.avancer("REVEIL", 0.)
        implantation = VueElectronique(apercu.modele)
        assert len(implantation.reperes) == 22
        from vue_electronique import police
        assert police(16).getlength("Électronique") > 0
        apercu.avancer(None, 5.)
        assert apercu.etat == "éveillé"
        apercu.avancer("DODO", 6.)
        apercu.avancer(None, 11.)
        assert apercu.etat == "endormi"
        import vosk
        import sounddevice
        from speech_languages import interpret
        model = mj.MjModel.from_xml_path(str(HERE / "reachy_fermeture.xml"))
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
        fil_http = threading.Thread(target=serveur.serve_forever, daemon=True)
        def pret():
            fil_http.start()
            print(url, flush=True)
            if not args.sans_navigateur:
                webbrowser.open(url)
        try:
            atelier.animer(pret)
        except KeyboardInterrupt:
            pass
        finally:
            if fil_http.is_alive():
                serveur.shutdown()
                fil_http.join()


if __name__ == "__main__":
    main()
