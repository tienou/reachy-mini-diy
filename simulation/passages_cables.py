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


class Passage:
    def __init__(self, trace, neutre):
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


class Cablage:
    def __init__(self, modele, neutre):
        routes = json.loads((HERE.parent/"pollen-diy"/"passages-branches.json").read_text("utf-8"))
        self.passages = {}
        self.catalogue = {}
        self.maillages = {}
        self.sol = modele.geom("floor").id
        for i, trace in enumerate(routes):
            a, b = trace["de"], trace["vers"]
            if (a, b) == ("GPIO", "DHT22"):
                plan = HERE.parent / "impression-mm" / "passage-dht22" / "fil-dht22.json"
                cordon = json.loads(plan.read_text("utf-8"))
                points = cordon["points_avec_extremites_mm"]
                trace = dict(de=a, vers=b, points_mm=points[1:-1],
                             sorties_prises_mm=[points[0], points[-1]],
                             rayon_enveloppe_mm=cordon["rayon_enveloppe_mm"])
            ident = {("JR 5", "S3"): "S3", ("LED", "Henge"): "VOYANT"}.get((a, b), f"R{i+1}")
            self.passages[ident] = Passage(trace, neutre)
            rgb = colorsys.hsv_to_rgb((i*.618034 + .04) % 1, .77, 1.)
            rgb = {"S3": (.04,.81,.89), "VOYANT": (1.,.76,.12)}.get(ident, rgb)
            self.catalogue[ident] = dict(de=a, vers=b, couleur=rgb,
                                         option=a in GROUPES_OPTIONS or b in GROUPES_OPTIONS)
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
            if ident in selection:
                geom.segid = self.indices[ident]
                geom.rgba[:] = (*self.catalogue[ident]["couleur"], 1.)
                geom.emission = .35
            elif not electronique:
                geom.rgba[3] = min(geom.rgba[3], .10)
            elif geom.rgba[3] >= .99:
                geom.segid = 255  # Composant opaque : canal rouge nul dans la carte de sélection.
        axes, taille = np.eye(3).ravel(), np.zeros(3)
        for ident in self.catalogue:
            if ident not in selection:
                continue
            if ident == "FAISCEAU":
                points, rayon = faisceau, .0045
            elif ident in self.passages:
                passage = self.passages[ident]
                points, rayon = passage.courbe(donnees), passage.rayon
            else:
                tete = donnees.site("head")
                reperes[ident] = np.asarray(REPERES_TETE[ident]) @ tete.xmat.reshape(3,3).T / 1000 + tete.xpos
                continue
            arc = np.r_[0., np.linalg.norm(np.diff(points, axis=0), axis=1).cumsum()]
            milieu = np.array([np.interp(arc[-1]/2, arc, axe) for axe in points.T])
            reperes[ident] = (points[0], milieu, points[-1])
            couleur = np.array([*self.catalogue[ident]["couleur"], 1.], dtype=np.float32)
            for debut, fin in zip(points, points[1:]):
                geom = scene.geoms[scene.ngeom]
                mj.mjv_initGeom(geom, mj.mjtGeom.mjGEOM_CAPSULE, taille, debut, axes, couleur)
                mj.mjv_connector(geom, mj.mjtGeom.mjGEOM_CAPSULE, rayon, debut, fin)
                geom.emission = .35
                geom.segid = self.indices[ident]
                scene.ngeom += 1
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
