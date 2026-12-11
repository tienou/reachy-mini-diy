"""Exporter les pièces imprimées et les dix sorties de la Servo 2040 sur la scène K de 1,25 mm."""
import json
import sys
import xml.etree.ElementTree as ET

import numpy as np

from exporter_chapes_k import CAD, ROOT, mouvements, scene

ETUDE = CAD / "etudes/cablage-atelier-k"
sys.path.insert(0, str(ETUDE))
from essai_bague import Etude, bague_seule, degager, solide, surface
from scene_bague import DEST, ecrire_stl

KIT = ROOT / "impression-mm/biellettes-aliexpress/prototype-chapes-K"
SOURCE = DEST / "ancrages/cordons"


def exporter():
    robot = ET.parse(SOURCE / "robot.xml")
    corps = robot.find(".//body[@name='body_down_3dprint']")
    assets = robot.find("asset")
    etude = Etude(SOURCE / "scene.xml")
    reference = Etude()
    mesures = json.loads((KIT / "controle-jupe-cordons-125.json").read_bytes())

    def local(points):
        return (points - etude.t0) @ etude.r0

    def vecteur(v):
        return " ".join(f"{x:.14g}" for x in v)

    def ajouter_piece(nom, origine, fichier):
        # Garder le STL en coordonnées d'impression et poser son repère sur le corps.
        assets.append(ET.Element("mesh", name=nom, file=str(fichier), scale=".001 .001 .001"))
        quat = etude.torse.xquat.copy()
        quat[1:] *= -1
        return ET.SubElement(corps, "geom", name=nom, mesh=nom, type="mesh", mass="0", group="1",
                             contype="0", conaffinity="0", pos=vecteur(local(origine)/1000), quat=vecteur(quat))

    for nom in ("couvercle_etage", "Pi-support", "Servo-support", "HP-support"):
        corps.remove(corps.find(f"geom[@name='{nom}']"))
    jupe = ajouter_piece("jupe_K_125", np.array([0, 0, mesures["ancrages"]["stl_z_min_monde_mm"]]),
                         KIT / "coque-prototype/jupe-supports-K.stl")
    jupe.set("material", "body_down_3dprint_material")

    # La bague a été centrée en XY et posée à Z=0 pour l'impression.
    bague = degager(bague_seule())
    v, _ = surface(bague)
    origine = np.r_[(v.min(0)[:2]+v.max(0)[:2])/2, v[:, 2].min()]
    delta = etude.t0-reference.t0
    hp = solide(*etude.fixe("makermind")) - bague.translate(delta)
    p, f = surface(hp)
    fichier = SOURCE / "makermind-sans-bague.stl"
    ecrire_stl(fichier, local(p), f)
    assets.find("mesh[@name='geo-makermind']").set("file", str(fichier))
    anneau = ajouter_piece("bague_HP_K", origine+delta, KIT / "coque-prototype/bague-inferieure-HP-K.stl")
    anneau.set("rgba", ".36 .43 .48 1")
    for nom, ligne in mesures["entrees"]["lignes_monde"].items():
        geom = corps.find(f"geom[@name='cordon_{nom}']")
        geom.set("rgba", ".16 .20 .24 1" if nom == "USB" else ".47 .25 .13 1")
        for suffixe, point in zip(("debut", "milieu", "fin"), (ligne[0], ligne[len(ligne)//2], ligne[-1])):
            ET.SubElement(corps, "site", name=f"{nom}_{suffixe}", pos=vecteur(local(point)/1000),
                          size=".0001", rgba="0 0 0 0", group="5")
    from makermind_colle import configurer, produire
    from fusibles_precables import configurer as configurer_fusibles, produire as produire_fusibles
    produire()
    produire_fusibles()
    scene(robot, SOURCE, "compact-k")
    installe = ET.parse(CAD / "robot-compact-k.xml")
    configurer(installe)
    configurer_fusibles(installe)
    installe.write(CAD / "robot-compact-k.xml", encoding="utf-8", xml_declaration=True)
    from exporter_cordons_connecteurs import exporter_cordons
    exporter_cordons()
    mouvements(SOURCE / "scene.xml", SOURCE, "mouvements-compact.npz")


if __name__ == "__main__":
    exporter()
