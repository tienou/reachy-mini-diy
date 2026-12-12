"""Vue en transparence et repères des composants du prototype Pollen DIY."""
from functools import lru_cache

import mujoco as mj
import numpy as np
from PIL import ImageDraw, ImageFont
from gestes import HERE


# La première géométrie porte le repère. Les suivantes complètent le même composant.
MODULES = (
    ("Raspberry Pi 4", "pi4_pcb pi4_ports pi4_fiches pi4_usbc pi4_gpio pi4_composants"),
    ("Servo 2040", "servo2040_cablee fiches_jr fiche_usb_servo sortie_bornier_servo"),
    ("Henge 5 V", "henge henge_connectique"), ("MakerMind 5 W", "hp_5w_gabarit"),
    ("OV4689", "ov4689_camera"), ("reSpeaker Circular-4", "flex_circular4 nappe_flex"),
    ("XIAO", "flex_xiao"), ("USB-C PD", "cartouche-usbc-pd"),
    ("Q1 · 2814", "coupure-generale-2814"), ("Q2 · 2815", "coupure-servos-2815"),
    ("F1 · PF5", "porte-fusible-lame-reserve"), ("F2 · PF5", "porte-fusible-servos-reserve"),
    ("ON/OFF", "bascule-volume-reserve"),
)
OPTIONS = (("PN532", "lecteur_pn532"), ("NFC", "antenne_nfc coaxial_nfc"),
           ("GY-521", "gy521 prise_gy521"), ("LD2450", "LD2450 prise_radar"),
           ("LTR-303", "LTR-303 prise_LTR"), ("DHT22", "DHT22"),
           ("Jack 3,5 mm", "jack-audio-volume-reserve"), ("LED", "voyant-3mm-reserve"))
SERVOS = tuple((f"MG90S · {i}", f"mg90s_stewart_{i}") for i in range(1, 7)) + (
    ("MG90S · yaw", "mg90s_yaw"), ("MG90S · L", "mg90s_antenna_left"),
    ("MG90S · R", "mg90s_antenna_right"),
)
COULEURS = ("#68eee2", "#ffd273", "#a9c5ff")
TRADUCTIONS = {
    "fr": ("option", "pivot", "antenne G", "antenne D", "cou"),
    "en": ("optional", "base", "left antenna", "right antenna", "neck"),
    "de": ("optional", "Basis", "Antenne L", "Antenne R", "Hals"),
    "es": ("opcional", "base", "antena I", "antena D", "cuello"),
    "it": ("opzionale", "base", "antenna S", "antenna D", "collo"),
    "pt": ("opcional", "base", "antena E", "antena D", "pescoço"),
    "nl": ("optie", "basis", "antenne L", "antenne R", "nek"),
}
FONCTIONS = {
    "OV4689": ("Caméra", "Camera", "Kamera", "Cámara", "Camera", "Câmara", "Camera"),
    "MakerMind 5 W": ("HP", "Speaker", "Lautsprecher", "Altavoz", "Altoparlante", "Altifalante", "Speaker"),
    "reSpeaker Circular-4": ("Micros", "Mics", "Mikros", "Micros", "Microfoni", "Micros", "Microfoons"),
    "NFC": ("Antenne", "Antenna", "Antenne", "Antena", "Antenna", "Antena", "Antenne"),
    "PN532": ("Lecteur", "Reader", "Leser", "Lector", "Lettore", "Leitor", "Lezer"),
    "GY-521": ("IMU",)*7, "LD2450": ("Radar",)*7,
    "LTR-303": ("Lumière", "Light", "Licht", "Luz", "Luce", "Luz", "Licht"),
    "DHT22": ("T° / humidité", "Temp / humidity", "Temp / Feuchte", "T° / humedad", "T° / umidità", "T° / humidade", "Temp / vocht"),
}
LANGUES = ("fr", "en", "de", "es", "it", "pt", "nl")


@lru_cache(maxsize=24)
def police(taille):
    return ImageFont.truetype(HERE / "atelier" / "polices" / "NotoSans-Regular.ttf", taille)


class VueElectronique:
    def __init__(self, modele):
        peaux = {"body_foot_3dprint", "essai_8", "body_top_3dprint", "body_down_3dprint",
                 "logement_body_down_3dprint", "jupe_K_125", "head_front_3dprint",
                 "head_back_3dprint", "head_mic_3dprint", "big_lens_d40", "small_lens_d30",
                 "lens_cap_d30_3dprint", "lens_cap_d40_3dprint", "glasses_dolder_3dprint"}
        self.parois = [i for i in range(modele.ngeom)
                       if modele.geom_type[i] == mj.mjtGeom.mjGEOM_MESH
                       and modele.mesh(modele.geom_dataid[i]).name in peaux]
        double = mj.mj_name2id(modele, mj.mjtObj.mjOBJ_GEOM, "duo_cam") >= 0
        verres = ("duo_verre-petit", "duo_verre-grand") if double else ("verre_c3",)
        self.parois.extend(modele.geom(n).id for n in verres)
        self.option_interieur = mj.MjvOption()
        self.option_interieur.geomgroup[5] = 1  # Sections des supports moulés dans les parois.
        self.reperes = []
        self.couleurs = {}
        self.sol = modele.geom("floor").id
        modules = (*MODULES, ("LCD · ESP32-C3", "lcd_c3 carte_c3 fiche_c3"))
        if double:
            modules = [(nom, "duo_cam duo_SH1" if nom == "OV4689" else pieces)
                       for nom, pieces in MODULES]
            modules.extend([("LCD 1 · ESP32-C3", "duo_carte-1 duo_prise-1"),
                            ("LCD 2 · ESP32-C3", "duo_carte1 duo_prise1")])
        if mj.mj_name2id(modele, mj.mjtObj.mjOBJ_GEOM, "pi-axial") >= 0:
            groupes = {"Raspberry Pi 4": "pi-axial", "Servo 2040": "servo2040_cablee",
                       "MakerMind 5 W": "makermind"}
            modules = [(nom, groupes.get(nom, pieces)) for nom, pieces in modules]
        if mj.mj_name2id(modele, mj.mjtObj.mjOBJ_GEOM, "paire_hp_colle") >= 0:
            modules = [(nom.replace("PF5", "5 × 20 mm"), pieces) for nom, pieces in modules]
        for famille, composants in enumerate((modules, OPTIONS, SERVOS)):
            couleur = COULEURS[famille]
            rgb = [int(couleur[i:i+2],16)/255 for i in (1,3,5)]
            for nom, pieces in composants:
                ids = [modele.geom(piece).id for piece in pieces.split()]
                self.reperes.append((nom, ids[0], famille))
                for identifiant in ids:
                    self.couleurs[identifiant] = rgb
        if mj.mj_name2id(modele, mj.mjtObj.mjOBJ_GEOM, "bague_HP_K") >= 0:
            self.couleurs[modele.geom("bague_HP_K").id] = [.48, .55, .62]
            for prise in ["USB", *(f"JR{i}" for i in range(1,18,2))]:
                identifiant = modele.geom("cordon_" + prise).id
                self.couleurs[identifiant] = modele.geom_rgba[identifiant, :3].copy()

    def rendre_interieur(self, rendu, modele, donnees, camera):
        groupes = modele.geom_group[self.parois].copy()
        try:
            modele.geom_group[self.parois] = 4
            rendu.update_scene(donnees, camera=camera, scene_option=self.option_interieur)
        finally:
            modele.geom_group[self.parois] = groupes

    def eclairer(self, scene):
        for geom in scene.geoms[:scene.ngeom]:
            if geom.objtype != mj.mjtObj.mjOBJ_GEOM or geom.objid == self.sol:
                continue
            rgb = self.couleurs.get(geom.objid)
            if rgb is None:
                geom.rgba[3] = min(geom.rgba[3], .10)
            else:
                geom.rgba[:] = (*rgb, 1)
                geom.emission = .32

    def annoter(self, image, scene, donnees, langue):
        largeur, hauteur = image.size
        camera = mj.mjv_averageCamera(*scene.camera)
        droite = np.cross(camera.forward, camera.up)
        focale = hauteur * camera.frustum_near / (camera.frustum_top - camera.frustum_bottom)
        option, pivot, gauche, droite_nom, cou = TRADUCTIONS[langue]
        points = []
        for nom, identifiant, famille in self.reperes:
            delta = donnees.geom_xpos[identifiant] - camera.pos
            profondeur = np.dot(delta, camera.forward)
            if profondeur <= camera.frustum_near:
                continue
            x = largeur/2 + focale*np.dot(delta, droite)/profondeur
            y = hauteur/2 - focale*np.dot(delta, camera.up)/profondeur
            if not (0 <= x < largeur and 0 <= y < hauteur):
                continue
            if nom in FONCTIONS:
                nom = f"{FONCTIONS[nom][LANGUES.index(langue)]} {nom}"
            if famille == 1:
                nom = f"{nom} ({option})"
            elif famille == 2:
                code = nom.split()[-1]
                fonction = {"yaw":pivot, "L":gauche, "R":droite_nom}.get(code, f"{cou} {code}")
                nom = f"MG90S · {fonction}"
            points.append((x, y, nom, COULEURS[famille]))

        dessin = ImageDraw.Draw(image)
        taille = max(10, min(24, largeur//68, hauteur//30))
        fonte = police(taille)
        pas = taille + 8
        marge = max(4, largeur//90)
        points.sort(key=lambda p:p[0])
        milieu = (len(points)+1)//2
        etiquettes = []
        for a_gauche, colonne in ((True, points[:milieu]), (False, points[milieu:])):
            colonne.sort(key=lambda p:p[1])
            precedent = -pas
            for i,(x,y,nom,couleur) in enumerate(colonne):
                centre = min(max(y, precedent+pas, pas), hauteur-pas*(len(colonne)-i))
                precedent = centre
                largeur_nom = int(dessin.textlength(nom, font=fonte)) + 12
                bord = marge if a_gauche else largeur-marge-largeur_nom
                ancre = bord+largeur_nom if a_gauche else bord
                dessin.line([(ancre,centre),(x,y)], fill=couleur, width=max(1,taille//9))
                dessin.ellipse((x-3,y-3,x+3,y+3), fill=couleur)
                etiquettes.append((bord,centre,largeur_nom,nom,couleur))
        for bord, centre, longueur, nom, couleur in etiquettes:
            dessin.rounded_rectangle((bord,centre-pas/2+1,bord+longueur,centre+pas/2-1),
                                     radius=4, fill="#192e3c", outline=couleur)
            dessin.text((bord+6,centre), nom, anchor="lm", fill="white", font=fonte)
