"""Interface locale de Reachy. Lancer avec python simulation/atelier.py."""
import argparse
import hashlib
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
from speech_languages import COMMANDS, model_path
from atelier_audio import Listening
from emotions import EMOTIONS, CATALOGUE
from apercu_pollen import ApercuPollen
from guide_jr import GuideJR
from pilote_local import PiloteLocal
from vue_electronique import VueElectronique
from oeil_c3 import DOSSIER, SUPPORTS, afficher_yeux, pieces_oeil
from pieces_impression import inventaire, montage, pieces_compactes
from conversation import repliquer, ErreurVoix
from coffre_voix import coffre


VUES = {"face": 180, "trois-quarts": 145, "profil": 95}


# Teintes de coque inspirées de la photo de référence dans docs/.
COULEURS_COQUE = {
    "BLEU": ("Bleu glacier", "#92cecf"),
    "MARINE": ("Bleu marine mat ELEGOO", "#2d3f6f"),
    "VERT": ("Vert pomme", "#b4cc4b"),
    "JAUNE": ("Jaune soleil", "#f7bf36"),
    "ROUGE": ("Rouge corail", "#e66042"),
    "BLANC": ("Blanc", "#ffffff"),
}

ZONES_COULEUR = ("TETE", "CORPS", "CORPS_BAS", "MOYEU_G", "MOYEU_D")


def teinter_piece(modele, zone, couleur):
    rgb = np.frombuffer(bytes.fromhex(COULEURS_COQUE[couleur][1][1:]), dtype=np.uint8) / 255.
    if zone in ("TETE", "CORPS", "CORPS_BAS"):
        pieces = ("head_front", "head_back", "head_mic") if zone == "TETE" else (("body_top",) if zone == "CORPS" else ("body_down",))
        for piece in pieces:
            modele.material(piece + "_3dprint_material").rgba[:3] = rgb
    else:
        # Les deux pastilles partagent un matériau. Teinter seulement la géométrie
        # de la pastille portée par l'articulation choisie.
        joint = modele.joint("left_antenna" if zone == "MOYEU_G" else "right_antenna")
        pastille = modele.mesh("antenna_body_3dprint").id
        (ident,) = np.flatnonzero((modele.geom_bodyid == joint.bodyid[0]) &
                                  (modele.geom_type == mj.mjtGeom.mjGEOM_MESH) &
                                  (modele.geom_dataid == pastille))
        modele.geom_rgba[ident, :3] = rgb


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
ACTIONS.update("COQUE_" + cle for cle in COULEURS_COQUE)
ACTIONS.update(f"TEINTE_{zone}_{cle}" for zone in ZONES_COULEUR for cle in COULEURS_COQUE)
ACTIONS.update("LANG_" + lang for lang in COMMANDS)
ACTIONS.update(("FAISCEAU_ON", "FAISCEAU_OFF"))
ACTIONS.update(("S3_ON", "S3_OFF", "VOYANT_ON", "VOYANT_OFF"))
ACTIONS.update(("ELECTRONIQUE_ON", "ELECTRONIQUE_OFF"))
ACTIONS.update(("INTERIEUR_ON", "INTERIEUR_OFF"))
ACTIONS.update(("IRIS_0", "IRIS_1", "IRIS_2"))
ACTIONS.update(("ROTULES_POLLEN", "ROTULES_ALIEXPRESS"))
FICHIERS = {"/": ("index.html", "text/html; charset=utf-8"),
            "/atelier.css": ("atelier.css", "text/css"), "/atelier.js": ("atelier.js", "text/javascript"),
            "/pico.js": ("pico/pico.js", "text/javascript"),
            "/facefinder": ("pico/facefinder", "application/octet-stream"),
            "/i18n.js": ("i18n.js", "text/javascript"),
            "/pcm.js": ("pcm.js", "text/javascript")}
FICHIERS["/pieces.js"] = ("pieces.js","text/javascript")
FICHIERS["/cables.js"] = ("cables.js","text/javascript")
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
        self.choix_cables = set()
        self.pieces = sorted(inventaire(HERE.parent/"pollen-diy").items(), key=lambda item: item[0].name)
        self.pieces_k = pieces_compactes(HERE.parent/"pollen-diy")
        self.image = b""
        self.trame_interactive = b""
        self.etat = b"{}"
        self.micro = None
        self.erreur_micro = ""
        self.point_de_vue = ("trois-quarts", (145., -12., 0.))
        self.lacet_jr = 0
        self.zoom = 100
        self.stop = threading.Event()
        self.lang = "fr"
        self.preferences = Path(os.environ["REACHY_PREFERENCES"]) if os.getenv("REACHY_PREFERENCES") else None
        if self.preferences and self.preferences.is_file():
            saved = self.preferences.read_text(encoding="utf-8").strip()
            if saved in COMMANDS:
                self.lang = saved
        dossier = self.preferences.parent if self.preferences else Path(os.getenv("APPDATA") or os.getenv("XDG_CONFIG_HOME") or Path.home()/".config")/"atelier-reachy"
        self.fichier_couleur = dossier/"couleurs-pieces.json"
        self.fichier_rotules = dossier/"rotules.txt"
        self.rotules = "ALIEXPRESS"
        try:
            choix = self.fichier_rotules.read_text(encoding="utf-8").strip()
            if choix in ("POLLEN", "ALIEXPRESS"):
                self.rotules = choix
        except FileNotFoundError:
            pass
        except (OSError, UnicodeError) as exc:
            print(f"Lecture du choix des rotules impossible : {exc}", file=sys.stderr)
        self.couleurs = dict.fromkeys(ZONES_COULEUR, "BLANC")
        try:
            if self.fichier_couleur.exists():
                choix = json.loads(self.fichier_couleur.read_text(encoding="utf-8"))
                if isinstance(choix, dict):
                    choix.setdefault("CORPS_BAS", choix.get("CORPS"))
                    for zone in ZONES_COULEUR:
                        if isinstance(choix.get(zone), str) and choix[zone] in COULEURS_COQUE:
                            self.couleurs[zone] = choix[zone]
            else:
                ancienne = (dossier/"couleur-coque.txt").read_text(encoding="utf-8").strip()
                if ancienne in COULEURS_COQUE:
                    self.couleurs.update(TETE=ancienne, CORPS=ancienne, CORPS_BAS=ancienne)
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as exc:
            print(f"Lecture de la couleur de coque impossible : {exc}", file=sys.stderr)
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

    def charger_montage(self):
        apercu = ApercuPollen(rotules=self.rotules)
        neutre = mj.MjData(apercu.modele)
        neutre.qpos[:] = apercu.levee[-1]
        mj.mj_kinematics(apercu.modele, neutre)
        catalogue = montage(HERE.parent/"pollen-diy", self.pieces, apercu.modele, neutre)
        mesures = json.loads((HERE/"atelier"/"masses-pla.json").read_text(encoding="utf-8"))
        def ajouter_masses(catalogue, pieces):
            for piece, (fichier, echelle) in zip(catalogue, pieces, strict=True):
                mesure = mesures.get(fichier.name)
                if mesure and mesure["mm"] == echelle and mesure["sha256"] == hashlib.sha256(fichier.read_bytes()).hexdigest():
                    piece["grammesPLA"] = mesure["g"]

        ajouter_masses(catalogue, self.pieces)
        if self.rotules == "ALIEXPRESS":
            compactes = montage(HERE.parent/"pollen-diy", self.pieces_k, apercu.modele, neutre, "robot-compact-k.xml")
            ajouter_masses(compactes, self.pieces_k)
            for piece, nom in zip(compactes, ("Jupe-K-EXT.stl", "bague-collage-45-K.stl",
                                          "support-antenne-gauche.stl", "support-antenne-droit.stl",
                                          "Corps-bas-Q2.stl", "Pied-14mm-Q1.stl"), strict=True):
                piece["nom"] = nom
            catalogue.extend(compactes)
        for i, piece in enumerate(catalogue):
            piece["indexSTL"] = i
        catalogue = [p for p in catalogue if not p["nom"].startswith("lens_cap_d30")]
        if self.rotules == "ALIEXPRESS":
            catalogue = [p for p in catalogue if not p["nom"].startswith("patte-hp-") and p["nom"] not in (
                "body_foot_3dprint-equipe.stl", "body_down_3dprint-equipe.stl", "antenna_holder_l_3dprint-equipe.stl", "antenna_holder_r_3dprint-equipe.stl")]
        for i, piece in enumerate(pieces_oeil(apercu.modele, neutre)):
            piece["indexSTL"] = len(self.pieces) + len(self.pieces_k) + i
            catalogue.append(piece)
        self.catalogue = json.dumps(catalogue).encode()
        pilote = PiloteLocal(apercu)
        cablage = apercu.cablage
        self.choix_cables = {"CABLE_" + ident for ident in (*cablage.catalogue, "TOUS", "AUCUN", "GUIDE_JR")}
        if cablage.sorties_carte:
            self.choix_cables.add("CABLE_ENTREES_SERVO")
        if cablage.complets:
            self.choix_cables.update(("CABLE_CORDONS_SERVO", "CABLE_ANTENNES_FPC"))
        for zone, couleur in self.couleurs.items():
            teinter_piece(apercu.modele, zone, couleur)
        return apercu, pilote, cablage, VueElectronique(apercu.modele)

    def animer(self, pret):
        apercu, pilote, cablage, implantation = self.charger_montage()
        inspection = False
        guide = None
        vue_robot = None
        selection = set()
        electronique = False
        interieur = False
        iris = 1
        m, d = apercu.modele, apercu.donnees
        self.point_de_vue = ("face", (VUES["face"], 0., 0.))
        cam = mj.MjvCamera()
        camera(cam)
        cam.lookat[:] = [0, 0, .16]
        cam.distance, cam.elevation = .64, -12
        width, height = 1728, 1152
        m.vis.global_.offwidth, m.vis.global_.offheight = width, height
        with ExitStack() as cleanup, ExitStack() as graphics:
            rendu = None
            format_rendu = None
            cleanup.callback(self.ecoute, False)
            echeance = time.monotonic()
            prochain_rendu = echeance
            while not self.stop.is_set():
                try:
                    demande = self.commandes.get_nowait()
                except queue.Empty:
                    demande = None
                if demande in self.choix_cables:
                    choix = demande.removeprefix("CABLE_")
                    if choix == "GUIDE_JR" and not inspection:
                        if guide is None:
                            guide = GuideJR()
                        vue_robot = (self.point_de_vue, self.zoom)
                        self.point_de_vue = ("libre", (145., -47., 0.))
                        self.zoom = 100
                    elif choix != "GUIDE_JR" and inspection:
                        self.point_de_vue, self.zoom = vue_robot
                    inspection = choix == "GUIDE_JR"
                    selection = set(cablage.catalogue) if choix == "TOUS" else {choix}
                    if choix == "ENTREES_SERVO":
                        selection = set(cablage.sorties_carte)
                    if choix == "CORDONS_SERVO":
                        selection = set(cablage.complets)
                    if choix == "ANTENNES_FPC":
                        selection = {"FPC"} | {i for i, (prise, _, _) in cablage.complets.items() if prise in ("JR15", "JR17")}
                    selection.difference_update(("AUCUN", "GUIDE_JR"))
                elif demande in ("FAISCEAU_ON", "FAISCEAU_OFF", "S3_ON", "S3_OFF", "VOYANT_ON", "VOYANT_OFF"):
                    ident, mode = demande.split("_")
                    if mode == "ON":
                        selection.add(ident)
                    else:
                        selection.discard(ident)
                elif demande in ("ROTULES_ALIEXPRESS","ROTULES_POLLEN"):
                    choix = demande.removeprefix("ROTULES_")
                    if choix != self.rotules:
                        intention = pilote.intention
                        self.rotules = choix
                        apercu, pilote, cablage, implantation = self.charger_montage()
                        selection.intersection_update(cablage.catalogue)
                        m, d = apercu.modele, apercu.donnees
                        if intention == "REVEIL":
                            apercu.avancer("REVEIL", 0.)
                            apercu.avancer(None, apercu.durees_cycle[1])
                            pilote.intention, pilote.alimente = "REVEIL", True
                    try:
                        self.fichier_rotules.parent.mkdir(parents=True,exist_ok=True)
                        tmp = self.fichier_rotules.with_suffix(f".{os.getpid()}.tmp")
                        tmp.write_text(self.rotules,encoding="utf-8")
                        tmp.replace(self.fichier_rotules)
                    except OSError as exc:
                        print(f"Sauvegarde du choix des rotules impossible : {exc}", file=sys.stderr)
                elif demande and demande.startswith(("COQUE_", "TEINTE_")):
                    cible, couleur = demande.rsplit("_", 1)
                    zones = ("TETE", "CORPS", "CORPS_BAS") if cible == "COQUE" else (cible.removeprefix("TEINTE_"),)
                    for zone in zones:
                        self.couleurs[zone] = couleur
                        teinter_piece(m, zone, couleur)
                    try:
                        self.fichier_couleur.parent.mkdir(parents=True, exist_ok=True)
                        temporaire = self.fichier_couleur.with_suffix(f".{os.getpid()}.tmp")
                        temporaire.write_text(json.dumps(self.couleurs), encoding="utf-8")
                        temporaire.replace(self.fichier_couleur)
                    except OSError as exc:
                        print(f"Sauvegarde de la couleur de coque impossible : {exc}", file=sys.stderr)
                elif demande in ("ELECTRONIQUE_ON", "ELECTRONIQUE_OFF"):
                    electronique = demande == "ELECTRONIQUE_ON"
                elif demande in ("INTERIEUR_ON", "INTERIEUR_OFF"):
                    interieur = demande == "INTERIEUR_ON"
                elif demande in ("IRIS_0", "IRIS_1", "IRIS_2"):
                    iris = int(demande[-1])
                elif demande and demande.startswith("VIEW_"):
                    w, h = map(int, demande[5:].split("x"))
                    width, height = w, h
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
                with self.verrou_visage:
                    if self.visage is not None and self.dernier_visage > pilote.dernier_visage:
                        pilote.vers_visage(*self.visage,self.dernier_visage,time.monotonic(),camera_seule=True)
                pilote.avancer(demande)
                mode = apercu.etat
                self.autoriser_suivi(mode == "éveillé" and pilote.intention == "REVEIL")
                if time.monotonic() >= prochain_rendu:
                    vue, angles = self.point_de_vue
                    zoom = self.zoom
                    modele = guide.modele if inspection else m
                    format_voulu = (modele, width, height)
                    if format_rendu != format_voulu:
                        graphics.close()
                        modele.vis.global_.offwidth, modele.vis.global_.offheight = width, height
                        rendu = graphics.enter_context(mj.Renderer(modele, height=height, width=width, max_geom=6000))
                        format_rendu = format_voulu
                    cam.lookat[:] = (0, 0, .03 if inspection else .16)
                    cam.distance = (.165 if inspection else .64) * 100 / zoom
                    cam.azimuth = VUES["trois-quarts"]
                    reperes = {}
                    if inspection:
                        guide.definir_lacet(self.lacet_jr)
                        rendu.update_scene(guide.donnees, camera=cam)
                        guide.afficher(rendu.scene)
                    else:
                        if interieur:
                            implantation.rendre_interieur(rendu, m, d, cam)
                        else:
                            rendu.update_scene(d, camera=cam)
                        if electronique:
                            implantation.eclairer(rendu.scene)
                        elif not selection and not interieur:
                            afficher_yeux(rendu.scene, m, d, mode, time.monotonic(), iris)
                        if selection:
                            reperes = cablage.afficher(rendu.scene, d, selection, apercu.cable, electronique)
                    orienter_scene(rendu.scene, cam.lookat, angles)
                    rendu.scene.flags[mj.mjtRndFlag.mjRND_HAZE] = 0
                    image = io.BytesIO()
                    trame = Image.fromarray(rendu.render())
                    if electronique and not inspection:
                        implantation.annoter(trame, rendu.scene, d, self.lang)
                    trame.save(image, format="JPEG", quality=94, subsampling=0)
                    self.image = image.getvalue()
                    legendes, masque = cablage.carte_selection(rendu, reperes, width, height) if reperes else ({}, b"")
                    noms = json.dumps(legendes, separators=(",", ":")).encode()
                    self.trame_interactive = b"".join((len(noms).to_bytes(4, "big"), len(masque).to_bytes(4, "big"),
                                                       noms, masque, self.image))
                    mesures = dict.fromkeys(("pose", "contacts", "chargesAppuisN", "couple", "actifs"))
                    self.etat = json.dumps(dict(
                        rotules=self.rotules, couleur=self.couleurs["CORPS"], couleurs=self.couleurs, palette=COULEURS_COQUE, pollen=True, faisceau="FAISCEAU" in selection, s3="S3" in selection, voyant="VOYANT" in selection,
                        guideJR=inspection, lacetJR=self.lacet_jr, cables=sorted(selection), catalogueCables=cablage.catalogue, electronique=electronique, interieur=interieur, mode=mode, iris=iris,
                        tempsEmotion=round(apercu.temps_expression, 2) if mode in EMOTIONS else None,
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
    pieces = atelier.pieces + atelier.pieces_k + [(DOSSIER / nom, 1.) for nom in SUPPORTS]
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
            elif route == "/pieces.json":
                self.repondre(200, atelier.catalogue, "application/json")
            elif match := re.fullmatch(r"/piece/(\d{1,3})\.stl", route):
                i = int(match[1])
                if i >= len(pieces):
                    return self.repondre(404)
                self.repondre(200, pieces[i][0].read_bytes(), "model/stl")
            elif route == "/etat":
                self.repondre(200, atelier.etat, "application/json")
            elif route == "/scene.jpg":
                self.repondre(200, atelier.image, "image/jpeg")
            elif route == "/vue-3d":
                self.repondre(200, atelier.trame_interactive, "application/octet-stream")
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
            lacet = re.fullmatch(r"JR_(-?\d{1,2})", action)
            if lacet and -90 <= int(lacet[1]) <= 90:
                atelier.lacet_jr = int(lacet[1])
                return self.repondre(204)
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
            if action not in ACTIONS and action not in atelier.choix_cables and not viewport and not re.fullmatch("MICRO_ON_[0-9a-f]{16}", action):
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
        guide_jr = GuideJR()
        inspection = mj.MjvScene(guide_jr.modele, maxgeom=400)
        for angle in (-90, 0, 90):
            guide_jr.definir_lacet(angle)
            inspection.ngeom = 0
            guide_jr.afficher(inspection)
            assert inspection.ngeom == guide_jr.courbes.shape[1] - 1
        assert np.allclose(guide_jr.courbes[0, 0], guide_jr.courbes[-1, 0])
        assert np.linalg.norm(guide_jr.courbes[0, -1] - guide_jr.courbes[-1, -1]) > .05
        apercu = ApercuPollen()
        implantation = VueElectronique(apercu.modele)
        assert len(implantation.reperes) == 31
        from vue_electronique import FONCTIONS, TRADUCTIONS, police
        fonte = police(16)
        glyphe_absent = bytes(fonte.getmask("\u0378"))
        textes = [mot for table in (FONCTIONS, TRADUCTIONS) for ligne in table.values() for mot in ligne]
        for lettre in set("".join(textes) + "·"):
            if not lettre.isascii():
                assert bytes(fonte.getmask(lettre)) != glyphe_absent, f"Glyphe manquant : {lettre}"
        for choix in ("ALIEXPRESS", "POLLEN"):
            apercu = ApercuPollen(rotules=choix)
            assert len(VueElectronique(apercu.modele).reperes) == 31
            for numero in range(1, 7):
                existe = mj.mj_name2id(apercu.modele, mj.mjtObj.mjOBJ_GEOM, f"S{numero}_adaptateur") >= 0
                assert existe == (choix == "ALIEXPRESS")
            apercu.avancer("REVEIL", 0.)
            apercu.avancer(None, 5.)
            assert apercu.etat == "éveillé"
            for cmd, profil in apercu.expressions.items():
                apercu.avancer(cmd, 0.)
                apercu.avancer(None, profil["duration"] / (2 * profil["cycles"]))
                assert np.linalg.norm(apercu.donnees.qpos - apercu.levee[-1]) > .001
                apercu.avancer(None, profil["duration"])
                assert apercu.etat == "éveillé"
            apercu.avancer("DODO", 6.)
            apercu.avancer(None, 11.)
            assert apercu.etat == "endormi"
        scene = mj.MjvScene(apercu.modele, maxgeom=10000)
        cablage = apercu.cablage
        dht, = [k for k, v in cablage.catalogue.items() if v["de"] == "GPIO" and v["vers"] == "DHT22"]
        for poses in (apercu.levee, apercu.descente):
            for index in (0, len(poses)//2, -1):
                pose = poses[index]
                apercu.appliquer(pose)
                terminaison = cablage.passages[dht].courbe(apercu.donnees)[-1]
                assert np.linalg.norm(terminaison - apercu.donnees.geom("DHT22").xpos) < .017
                faisceau = apercu.faisceaux["levee" if poses is apercu.levee else "descente"][index]
                for selection in ({"S3"}, {"VOYANT"}, {dht}, set(cablage.catalogue)):
                    scene.ngeom = 0
                    cablage.afficher(scene, apercu.donnees, selection, faisceau)
                    n = sum(len(p.local)-1 for k,p in cablage.passages.items() if k in selection)
                    if "FAISCEAU" in selection:
                        n += len(faisceau)-1
                    assert scene.ngeom == n and n > 0
                    assert np.isfinite(scene.geoms[n-1].pos).all()
        import vosk
        import sounddevice
        from speech_languages import interpret
        assert apercu.modele.nu == 9
        pieces = inventaire(HERE.parent/"pollen-diy")
        assert len(pieces) == 31 and all(path.stat().st_size > 84 for path in pieces)
        catalogue = montage(HERE.parent/"pollen-diy", list(pieces.items()), apercu.modele, apercu.donnees)
        assert sum(len(piece["poses"]) for piece in catalogue) == 30
        assert {piece["nom"] for piece in catalogue if not piece["poses"]} == {
            "obturateur-jack-35.stl", "obturateur-voyant.stl", "essai-facade-arriere.stl"
        }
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
