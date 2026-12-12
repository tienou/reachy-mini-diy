"""Tracés de câblage de l'Atelier dans les repères de l'assemblage."""
import colorsys
import io
import json

import mujoco as mj
import numpy as np
from PIL import Image

from gestes import HERE


PIED = "body_foot_3dprint"
TORSE = "body_down_3dprint"
TETE = "xl_330"
PRISES_PIED = {"PD", "F1", "F1 sortie", "F2", "F2 sortie", "bascule", "LED", "jack", "lacet"}
GROUPES_OPTIONS = {"LED", "jack", "DHT22", "LTR303", "radar", "GY521", "NFC"}
SEGMENTS_COMMUNS = {
    ("Pi USB", "reprise cou"): "mic", ("GPIO", "reprise cou"): "imu",
    ("GPIO", "LTR303"): "lumiere", ("GPIO", "radar"): "radar",
    ("Pi USB caméra", "reprise cou"): "cam", ("jonction tête", "Flex"): "flex",
    ("jonction tête", "GY521"): "gy", ("jonction tête", "Flex SPK"): "spk",
}
# Extrémités et point de repère sur les deux maillages, en mm dans le site head.
# FPC : centres des faces terminales du ruban. NFC : prises U.FL de cablage_nfc.py.
REPERES_TETE = {
    "FPC": ((-3.1,-21,76.9684), (-3.1,0,48.825), (-3.1,32,82.2684)),
    "COAX": ((15.5,-47,34.2), (15.5,-51,65), (9,-17,88.8)),
}


def sommets_visuels(points):
    """Conserver les extrémités et les virages à 0,10 mm près pour le rendu."""
    garder = {0, len(points)-1}
    intervalles = [(0, len(points)-1)]
    while intervalles:
        i, j = intervalles.pop()
        if j <= i+1:
            continue
        axe = points[j] - points[i]
        delta = points[i+1:j] - points[i]
        u = np.clip((delta @ axe) / max(axe @ axe, 1e-20), 0., 1.)
        ecarts = np.linalg.norm(delta - u[:, None]*axe, axis=1)
        k = int(ecarts.argmax())
        if ecarts[k] > .00010:
            milieu = i+1+k
            garder.add(milieu)
            intervalles.extend(((i, milieu), (milieu, j)))
    return sorted(garder)


def voie_du_cou(faisceau, entree, sortie):
    """Transporter le plat du cordon dans le Ø9 et raccorder ses deux ancrages."""
    t = np.gradient(faisceau,axis=0)
    t /= np.linalg.norm(t,axis=1)[:,None]
    depart = entree-faisceau[0]
    arrivee = sortie-faisceau[-1]
    normal = depart-t[0]*(depart@t[0])
    normales = []
    for axe in t:
        normal = normal-axe*(normal@axe)
        normal /= np.linalg.norm(normal)
        normales.append(normal)
    normales = np.array(normales)
    angle = np.arctan2(np.cross(normales[-1],arrivee)@t[-1],normales[-1]@arrivee)
    arc = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(faisceau,axis=0),axis=1))]
    phase = angle*arc[:,None]/arc[-1]
    n = np.cos(phase)*normales + np.sin(phase)*np.cross(t,normales)
    # Centres à ±1,17 mm. Avec le ruban à plat, son coin extérieur
    # reste à hypot(3,625 ; 1,025+1,17) = 4,24 mm de l'axe de la gaine.
    points = faisceau+.00117*n
    points[0],points[-1] = entree,sortie
    return points


class Passage:
    def __init__(self, trace, neutre, support=None):
        debut, fin = trace["sorties_prises_mm"]
        raccord = trace.get("raccord_ext_mm", []) + trace.get("raccord_usb_mm", [])
        points = np.asarray([debut, *trace["points_mm"], *raccord, fin]) / 1000
        points = points[np.r_[True, np.linalg.norm(np.diff(points, axis=0), axis=1) > 1e-7]]
        indices = sommets_visuels(points)
        self.rayon = trace["rayon_enveloppe_mm"] / 1000
        a, b = trace["de"], trace["vers"]
        self.depart = PIED if a in PRISES_PIED else TORSE
        self.arrivee = PIED if b in PRISES_PIED else TORSE
        if a == "jonction tête":
            self.depart = self.arrivee = TETE
        if support:
            self.depart = self.arrivee = support

        def projeter(nom):
            corps = neutre.body(nom)
            return (points[indices] - corps.xpos) @ corps.xmat.reshape(3, 3)

        self.local = projeter(self.depart)
        if self.depart != self.arrivee:
            self.local_fin = projeter(self.arrivee)
            arc = np.r_[0., np.linalg.norm(np.diff(points, axis=0), axis=1).cumsum()]
            self.poids = (arc[indices] / arc[-1])[:, None]

    def courbe(self, donnees):
        def monde(local, nom):
            corps = donnees.body(nom)
            return local @ corps.xmat.reshape(3, 3).T + corps.xpos
        points = monde(self.local, self.depart)
        if self.depart != self.arrivee:
            points += self.poids * (monde(self.local_fin, self.arrivee) - points)
        return points


class PaireAlimentation:
    """Un tronçon fixe, un U de longueur quasi constante et deux fils sur le torse."""

    def __init__(self, traces, nom, sortie, neutre, rayon):
        self.rayon = rayon / 1000
        self.angles = np.rad2deg(traces["angles_rad"]) if "angles_rad" in traces else np.linspace(-10,10,81)
        bas = traces[nom + "-bas"] / 1000
        self.bas = bas[sommets_visuels(bas)]
        self.brins = []
        corps = neutre.body(TORSE)
        for fil in ("0", "1"):
            boucles = traces[nom + fil] / 1000
            haut = traces[sortie + fil] / 1000
            local = (haut[sommets_visuels(haut)] - corps.xpos) @ corps.xmat.reshape(3, 3)
            self.brins.append((boucles, local))

    def courbes(self, donnees):
        angle = np.degrees(donnees.joint("yaw_body").qpos.item())
        position = np.interp(angle, self.angles, np.arange(len(self.angles)))
        index = min(int(position), 79)
        fraction = position - index
        corps = donnees.body(TORSE)
        yield self.bas, 2 * self.rayon
        for boucles, local in self.brins:
            boucle = (1 - fraction) * boucles[index] + fraction * boucles[index + 1]
            haut = local @ corps.xmat.reshape(3, 3).T + corps.xpos
            yield np.vstack((boucle, haut[1:])), self.rayon


class Cablage:
    def __init__(self, modele, neutre):
        routes = json.loads((HERE.parent/"pollen-diy"/"passages-branches.json").read_text("utf-8"))
        self.passages = {}
        self.oeil = None
        self.alimentations = {}
        self.catalogue = {}
        self.maillages = {}
        self.reperes_audio = {}
        self.sorties_carte = {}
        self.complets = {}
        self.amorces = {}
        kit = HERE.parent/"pollen-diy/pieces/atelier-k"
        compact = mj.mj_name2id(modele,mj.mjtObj.mjOBJ_GEOM,"suite_USB") >= 0
        commun = mj.mj_name2id(modele,mj.mjtObj.mjOBJ_GEOM,"duo_Y") >= 0
        if compact:
            dossier = HERE.parent/"pollen-diy/atelier-commun"
            with np.load(dossier/"puissance.npz" if commun else kit/"k9/alimentation.npz") as archive:
                traces = dict(archive)
            if commun:
                segments = json.loads((dossier/"segments.json").read_bytes())
            fixes = {
                ("PD", "F1"): "PD-F1", ("F1 sortie", "Q1"): "F1-Q1",
                ("Q1", "Henge entrée"): "Q1-H", ("Henge", "F2"): "H-F2",
                ("bascule", "Q1"): "cmd", ("LED", "Henge"): "led",
                ("Q2", "bornier"): "Q2-EXT", ("GPIO", "Q2"): "commande",
            }
            suites = json.loads((kit/"trajets-connecteurs.json").read_bytes())
            bouts = json.loads((kit/"terminaisons-mobiles.json").read_bytes())
            with np.load(HERE/"guide-jr/lacet.npz") as archive:
                self.boucle = archive["points_mm"].astype(float)/1000
                self.rayon_boucle = float(archive["rayon_mm"])/1000
        def local(points, nom):
            b = neutre.body(nom)
            return (np.asarray(points)/1000-b.xpos) @ b.xmat.reshape(3,3)
        self.entree_par_liaison = {}
        self.sol = modele.geom("floor").id
        if compact:
            fil = json.loads((HERE / "atelier/oeil/cable.json").read_bytes())
            self.oeil = local(fil["corps"], TORSE), np.asarray(fil["tete"]) / 1000
            self.catalogue["OEIL"] = dict(nom="Q2 → USB-C · ESP32-C3", de="Q2", vers="ESP32-C3",
                                          couleur=(.30, .82, 1.), option=True)
            if commun:
                self.catalogue["OEIL"].update(nom="Q2 → Y · 2 × ESP32-C3", vers="2 × ESP32-C3")
                for nom in ("duo_Y", "duo_prise-1", "duo_prise1", "duo_USB-1", "duo_USB1", "duo_jonction"):
                    self.maillages[modele.geom(nom).id] = "OEIL"
                self.oeil = local(traces["Q2-duo"], TORSE), np.array([[0., 0., .0325], [-.005, .0003, .032], [-.00974, .00157, .028]])
            else:
                self.maillages[modele.geom("fiche_c3").id] = "OEIL"
        for i, trace in enumerate(routes):
            a, b = trace["de"], trace["vers"]
            if (a, b) == ("GPIO", "DHT22"):
                plan = HERE.parent / "impression-mm" / "passage-dht22" / "fil-dht22.json"
                cordon = json.loads(plan.read_text("utf-8"))
                points = cordon["points_avec_extremites_mm"]
                trace = dict(de=a, vers=b, points_mm=points[1:-1],
                             sorties_prises_mm=[points[0], points[-1]],
                             rayon_enveloppe_mm=cordon["rayon_enveloppe_mm"])
            if compact and a == "jonction tête" and b in ("antenne G","antenne D"):
                continue
            ident = {("JR 5", "S3"): "S3", ("LED", "Henge"): "VOYANT"}.get((a, b), f"R{i+1}")
            rgb = colorsys.hsv_to_rgb((i*.618034 + .04) % 1, .77, 1.)
            rgb = {"S3": (.04,.81,.89), "VOYANT": (1.,.76,.12)}.get(ident, rgb)
            self.catalogue[ident] = dict(de=a, vers=b, couleur=rgb,
                                         option=a in GROUPES_OPTIONS or b in GROUPES_OPTIONS)
            if commun and (a, b) == ("jonction tête", "caméra"):
                self.maillages[modele.geom("duo_video").id] = ident
                self.reperes_audio[ident] = None
                continue
            if commun and (a, b) in SEGMENTS_COMMUNS:
                points, rayon = segments[SEGMENTS_COMMUNS[a, b]]
                points = np.asarray(points)
                if a == "jonction tête":
                    tete = neutre.site("head")
                    points = points @ tete.xmat.reshape(3,3).T + 1000*tete.xpos
                self.passages[ident] = Passage(dict(de=a,vers=b,points_mm=points[1:-1],
                    sorties_prises_mm=[points[0],points[-1]],rayon_enveloppe_mm=rayon), neutre)
                continue
            if compact and (a, b) in fixes:
                points = traces[fixes[a, b]]
                support = TORSE if b in ("bornier", "Q2") else PIED
                nouveau = dict(de=a, vers=b, points_mm=points[1:-1],
                               sorties_prises_mm=[points[0], points[-1]],
                               rayon_enveloppe_mm=trace["rayon_enveloppe_mm"])
                self.passages[ident] = Passage(nouveau, neutre, support)
                continue
            if compact and (a, b) in (("F2 sortie", "Q2"), ("Henge", "Pi 5 V")):
                nom, sortie, rayon = ("F2", "F2-Q2", 1.4) if b == "Q2" else ("Pi", "Pi-5V", 1.2)
                self.alimentations[ident] = PaireAlimentation(traces, nom, sortie, neutre, rayon)
                self.catalogue[ident]["nom"] = f"{a} → {b} · deux fils à plat"
                continue
            if compact and b == "DHT22":
                self.maillages[modele.geom("fil_option_dht22").id] = ident
                self.sonde = ident
                continue
            if (a, b) == ("HP", "reprise cou") and mj.mj_name2id(modele, mj.mjtObj.mjOBJ_GEOM, "paire_hp_colle") >= 0:
                self.maillages[modele.geom("paire_hp_colle").id] = ident
                self.reperes_audio[ident] = [modele.site("audio_colle_"+p).id for p in ("debut","milieu","fin")]
                continue
            prise = a.replace(" ", "") if a.startswith("JR ") else "USB" if b == "USB Servo" else None
            if prise and mj.mj_name2id(modele, mj.mjtObj.mjOBJ_GEOM, "cordon_" + prise) >= 0:
                local_id = "ENTREE_" + prise
                sites = [modele.site(prise+"_"+s).id for s in ("debut","milieu","fin")]
                geom = modele.geom("cordon_"+prise).id
                self.maillages[geom] = ident
                self.amorces[geom] = local_id
                self.entree_par_liaison[ident] = local_id
                self.sorties_carte[local_id] = sites
                self.catalogue[local_id] = dict(nom=f"Servo 2040 · {prise} · 32 mm", de=f"Servo 2040 · {prise}",
                                               vers="32 mm", couleur=rgb, option=False)
                if compact:
                    points = suites[prise]
                    self.maillages[modele.geom("suite_"+prise).id] = ident
                    fin = None
                    if prise in bouts:
                        support = PIED if prise=="JR13" else TETE
                        fin = local(bouts[prise],support)
                        if support==TETE:
                            self.maillages[modele.geom("terminaison_"+prise).id] = ident
                    self.complets[ident] = (prise,local(points,TORSE),fin)
                    cible = {"USB":"Pi 4 · USB-A","JR13":"MG90S de lacet",
                             "JR15":"MG90S antenne gauche","JR17":"MG90S antenne droite"}.get(prise,"MG90S "+b)
                    self.catalogue[ident].update(nom=f"{prise} → {cible}",de=f"Servo 2040 · {prise}",vers=cible,complet=True)
                    if prise in ("JR15","JR17"):
                        self.catalogue[ident]["nom"] += " · support ouvert · sortie de 4,5 à 6 mm"
                    continue
            self.passages[ident] = Passage(trace, neutre)
            if b == "NFC":
                self.maillages[modele.geom("liaison_grove_nfc").id] = ident
        for ident, nom, couleur, geom, de, vers in (
            ("FAISCEAU", "Faisceau du cou Ø9 mm", (1.,.32,.03), None, "reprise cou", "jonction tête"),
            ("FPC", "Nappe des quatre micros", (.85,.51,.17), "nappe_flex", "reSpeaker / XIAO", "Flex Circular-4"),
            ("COAX", "Coaxial de l’antenne NFC", (.83,.25,.81), "coaxial_nfc", "PN532", "Antenne NFC"),
        ):
            self.catalogue[ident] = dict(nom=nom, de=de, vers=vers, couleur=couleur, option=ident == "COAX")
            if geom:
                self.maillages[modele.geom(geom).id] = ident
        self.indices = {ident: i for i, ident in enumerate(self.catalogue)}

    def afficher(self, scene, donnees, selection, faisceau, electronique=False):
        reperes = {}
        for geom in scene.geoms[:scene.ngeom]:
            geom.segid = -1
            if geom.objtype != mj.mjtObj.mjOBJ_GEOM or geom.objid == self.sol:
                continue
            ident = self.maillages.get(geom.objid)
            entree = self.amorces.get(geom.objid)
            if entree in selection and ident not in selection:
                ident = entree
            if ident in selection:
                geom.segid = self.indices[ident]
                geom.rgba[:] = (*self.catalogue[ident]["couleur"], 1.)
                geom.emission = .35
            elif not electronique:
                geom.rgba[3] = min(geom.rgba[3], .10)
            elif geom.rgba[3] >= .99:
                geom.segid = 255  # Composant opaque : canal rouge nul dans la carte de sélection.
        axes, taille = np.eye(3).ravel(), np.zeros(3)
        def dessiner(ident, points, rayon):
            couleur = np.array([*self.catalogue[ident]["couleur"], 1.], dtype=np.float32)
            for debut, fin in zip(points, points[1:]):
                geom = scene.geoms[scene.ngeom]
                mj.mjv_initGeom(geom, mj.mjtGeom.mjGEOM_CAPSULE, taille, debut, axes, couleur)
                mj.mjv_connector(geom, mj.mjtGeom.mjGEOM_CAPSULE, rayon, debut, fin)
                geom.emission = .35
                geom.segid = self.indices[ident]
                scene.ngeom += 1

        for ident in self.catalogue:
            if ident not in selection:
                continue
            if ident == "OEIL":
                bas, haut = self.oeil
                corps, tete = donnees.body(TORSE), donnees.site("head")
                debut = bas @ corps.xmat.reshape(3, 3).T + corps.xpos
                fin = haut @ tete.xmat.reshape(3, 3).T + tete.xpos
                # La paire rejoint la gaine au deuxième guide et en sort après la bride.
                ligne = np.vstack((debut, faisceau[3:-6], fin[::-1]))
                dessiner(ident, ligne, .00125)
                reperes[ident] = (debut[0], faisceau[len(faisceau)//2], fin[0])
                continue
            if ident in self.alimentations:
                courbes = list(self.alimentations[ident].courbes(donnees))
                for points, rayon in courbes:
                    dessiner(ident, points, rayon)
                ligne = courbes[1][0]
                reperes[ident] = (courbes[0][0][0], ligne[len(ligne)//2], ligne[-1])
                continue
            if ident == getattr(self, "sonde", None):
                reperes[ident] = (donnees.geom("pi-axial").xpos,
                                   donnees.geom("fil_option_dht22").xpos, donnees.geom("DHT22").xpos)
                continue
            if ident in self.complets:
                prise,local,fin = self.complets[ident]
                torse = donnees.body(TORSE)
                ligne = local @ torse.xmat.reshape(3,3).T + torse.xpos
                debut = donnees.site_xpos[self.sorties_carte["ENTREE_"+prise][0]]
                cible = ligne[-1]
                mobile = None
                if prise in ("JR15","JR17"):
                    tete = donnees.body(TETE)
                    cible = fin[-1] @ tete.xmat.reshape(3,3).T + tete.xpos
                    # Les deux conducteurs empruntent la même gaine du cou.
                    haut = fin[0] @ tete.xmat.reshape(3,3).T + tete.xpos
                    mobile = voie_du_cou(faisceau,ligne[-1],haut)
                    rayon = .001025
                elif prise=="JR13":
                    angle = np.clip(np.rad2deg(donnees.joint("yaw_body").qpos.item())+90,0,180)
                    i = min(int(angle),179)
                    alpha = angle-i
                    boucle = (1-alpha)*self.boucle[i]+alpha*self.boucle[i+1]
                    pied = donnees.body(PIED)
                    fin_monde = fin @ pied.xmat.reshape(3,3).T + pied.xpos
                    cible = fin_monde[-1]
                    mobile,rayon = np.vstack([boucle[::-1],fin_monde[1:]]),self.rayon_boucle
                reperes[ident] = (debut,ligne[len(ligne)//2],cible)
                if mobile is None:
                    continue
                points = mobile
            elif ident == "FAISCEAU":
                points, rayon = faisceau, .0045
            elif ident in self.reperes_audio:
                sites = self.reperes_audio[ident]
                if sites is None:
                    tete = donnees.site("head")
                    reperes[ident] = np.array([[-12.92,-1.07,37.91],[5,0,37],[22.999,0,35.5]]) @ tete.xmat.reshape(3,3).T / 1000 + tete.xpos
                else:
                    reperes[ident] = donnees.site_xpos[sites].copy()
                continue
            elif ident in self.sorties_carte:
                reperes[ident] = donnees.site_xpos[self.sorties_carte[ident]].copy()
                continue
            elif ident in self.passages:
                passage = self.passages[ident]
                points, rayon = passage.courbe(donnees), passage.rayon
            else:
                tete = donnees.site("head")
                reperes[ident] = np.asarray(REPERES_TETE[ident]) @ tete.xmat.reshape(3,3).T / 1000 + tete.xpos
                continue
            if ident not in self.complets:
                arc = np.r_[0., np.linalg.norm(np.diff(points, axis=0), axis=1).cumsum()]
                milieu = np.array([np.interp(arc[-1]/2, arc, axe) for axe in points.T])
                reperes[ident] = (points[0], milieu, points[-1])
            dessiner(ident, points, rayon)
        return reperes

    def carte_selection(self, rendu, reperes, largeur, hauteur):
        """Même caméra et mêmes surfaces que l'image. Le tampon de profondeur départage les croisements."""
        scene = rendu.scene
        cam = mj.mjv_averageCamera(*scene.camera)
        focale = hauteur * cam.frustum_near / (cam.frustum_top - cam.frustum_bottom)
        droite = np.cross(cam.forward, cam.up)
        legendes = {}
        for ident, points in reperes.items():
            vecteurs = np.asarray(points) - cam.pos
            coords = []
            for v, z in zip(vecteurs, vecteurs @ cam.forward):
                coords.append([round(largeur/2 + focale*(v @ droite)/z, 1),
                               round(hauteur/2 - focale*(v @ cam.up)/z, 1)] if z > cam.frustum_near else None)
            legendes[ident] = dict(pixel=self.indices[ident]+1, points=coords)
        masque = b""
        if len(reperes) > 1:
            flags = scene.flags.copy()
            try:
                scene.flags[mj.mjtRndFlag.mjRND_SEGMENT] = True
                scene.flags[mj.mjtRndFlag.mjRND_IDCOLOR] = True
                pixels = rendu.render()[:,:,0]
            finally:
                scene.flags[:] = flags
            flux = io.BytesIO()
            Image.fromarray(pixels).save(flux, format="PNG", compress_level=1)
            masque = flux.getvalue()
        return legendes, masque
