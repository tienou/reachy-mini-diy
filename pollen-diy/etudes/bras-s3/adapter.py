"""Palonnier expérimental. Toutes les cotes sont en mm dans le repère du servo S3."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import os
import math
import numpy as np

ICI = Path(__file__).resolve().parent
CAO = ICI.parents[1]
sys.path.insert(0, str(CAO))
from cao import M, cyl, exporter, union

BASE = CAO.parent / "build" / "variante-46-pleine"
SORTIE = CAO.parent / "build" / "essai-bras-s3"
RAYON = 40
PAS_AILE = 9  # à relever sur le palonnier fourni avec le servo
VARIANTE_S3 = "captif-60deg"
ANGLE_EMBASE = 60.0  # repère du servo S3, autour de l'axe du palonnier


def hexagone(x, surplats, bas, haut):
    return M.cylinder(haut-bas, surplats/math.sqrt(3), surplats/math.sqrt(3), 6).translate([x, 0, bas])

def logement_captif(ailes_servo, moyeu, vis_centre, vis, ecrou, angle=0, pas_aile=PAS_AILE):
    # Même palonnier cannelé et mêmes deux perçages que dans l'essai initial.
    # Les têtes fraisées M2 affleurent côté carte, les écrous sont sous les ailes.
    siege = .3
    fond = siege - 4
    gauche = cyl(-pas_aile, 0, 2.5, 2.5, 4.8)
    droite = cyl(pas_aile, 0, 2.8, 2.5, 4.8)
    centre = cyl(0, 0, 4.2, 2.5, 4.8)
    coude = cyl(18, 0, 2.9, -.8, 2.4)
    poignee = cyl(32, 0, 2.75, -1.6, 1.2)
    bague = hexagone(RAYON, 8.3, fond, .8)
    portee = cyl(RAYON, 0, 2.25, 1.4, 2)
    embase = M.batch_hull([gauche, centre, droite]).rotate([0, 0, angle])
    renfort = M.batch_hull([centre, droite]) if angle else droite
    bras = union([embase, renfort, M.batch_hull([droite, coude]),
                  M.batch_hull([coude, poignee]), M.batch_hull([poignee, bague]),
                  M.batch_hull([hexagone(RAYON, 8.3, .7, .8), portee])])
    bras -= union([hexagone(RAYON, 5.85, fond-.1, siege),
                   cyl(RAYON, 0, 1.6, siege-.1, 2.1), cyl(0, 0, 2.75, 2.4, 5)])
    attaches = [vis_centre]
    for x in (-pas_aile, pas_aile):
        tete = M.cylinder(1, 1, 2, 72).translate([x, 0, 3.8])
        bras -= union([cyl(x, 0, 1.1, 2.4, 4.9), tete]).rotate([0, 0, angle])
        attaches.extend([tete, cyl(x, 0, 1, -1.2, 3.8), hexagone(x, 4, -.8, .8)])
    return dict(adaptateur=bras, palonnier_fourni=union([ailes_servo, moyeu]).rotate([0, 0, angle]),
                fixations_m2=union(attaches).rotate([0, 0, angle]), vis_m3x18=vis,
                ecrou_frein_m3=ecrou.translate([0, 0, siege+1.5]))


def pieces(variante="origine", *, angle_embase=None, pas_aile=PAS_AILE):
    if angle_embase is not None and variante != VARIANTE_S3:
        raise ValueError("L'angle de l'embase se règle sur l'adaptateur à écrou captif.")
    ailes = [cyl(x, 0, 3.2, 2.5, 5.5) for x in (-PAS_AILE, PAS_AILE)]
    centre = cyl(0, 0, 4.2, 2.5, 5.5)
    coude = cyl(26, 0, 3.2, -1.5, 2)
    bout = cyl(RAYON, 0, 3.35, -1.5, 2)
    bras = union([M.batch_hull([*ailes, centre]), M.batch_hull([ailes[1], coude]),
                  M.batch_hull([coude, bout])])
    bras -= union([cyl(0, 0, 2.75, 2, 6), cyl(RAYON, 0, 1.6, -2, 3)] +
                  [cyl(x, 0, 1.1, 2, 6) for x in (-PAS_AILE, PAS_AILE)])
    # Gabarit de l'accessoire cannelé fourni, pour réserver son volume.
    ailes_servo = M.batch_hull([cyl(x, 0, 2.45, .8, 2.5) for x in (-pas_aile, pas_aile)])
    moyeu = cyl(0, 0, 3.4, -2.0, 2.5)
    palonnier = union([ailes_servo, moyeu])
    vis_centre = cyl(0, 0, 2.35, 2.5, 4.0)
    attaches = [vis_centre]
    for x in (-PAS_AILE, PAS_AILE):
        attaches.extend([cyl(x, 0, 1, .6, 8), cyl(x, 0, 1.95, -.7, .8),
                         hexagone(x, 4, 5.5, 7.5)])
    # Tête fraisée à 90°, en appui sur l'entrée cylindrique de la bille Pollen.
    haut = 11.85
    vis = union([cyl(RAYON, 0, 1.5, haut-18, 10.25),
                 M.cylinder(1.5, 1.5, 3, 72).translate([RAYON, 0, 10.25]),
                 cyl(RAYON, 0, 3, 11.75, haut)])
    ecrou = hexagone(RAYON, 5.5, -5.5, -1.5) - cyl(RAYON, 0, 1.5, -6, -1)
    if variante in ("captif", "captif-coque", VARIANTE_S3):
        angle = (ANGLE_EMBASE if angle_embase is None else angle_embase) if variante == VARIANTE_S3 else 0
        return logement_captif(ailes_servo, moyeu, vis_centre, vis, ecrou, angle, pas_aile)
    if variante in ("inversee", "inversee-fraisee"):
        # La face de la bille portant l'écrou est à +10,25 mm.
        ecrou = ecrou.translate([0, 0, 15.75])
        # Face inférieure plane de la tête de vis. Dans le trou droit Ø3,2
        # le cône rencontre le bord à r=1,6 et reste saillant de 1,50 mm.
        face = -3.0
        if variante == "inversee-fraisee":
            face = -1.5
            fraisure = M.cylinder(1.4, 3, 1.6, 72).translate([RAYON, 0, face+.1])
            bras -= union([cyl(RAYON, 0, 3, face-.1, face+.1), fraisure])
        vis = union([cyl(RAYON, 0, 3, face, face+.1),
                     M.cylinder(1.5, 3, 1.5, 72).translate([RAYON, 0, face+.1]),
                     cyl(RAYON, 0, 1.5, face+1.6, face+18)])
    elif variante != "origine":
        raise ValueError(variante)
    return dict(adaptateur=bras, palonnier_fourni=palonnier, fixations_m2=union(attaches),
                vis_m3x18=vis, ecrou_frein_m3=ecrou)


def construire(variante="origine"):
    sortie = SORTIE if variante == "origine" else SORTIE.with_name(SORTIE.name+"-"+variante)
    sortie.mkdir(exist_ok=True, parents=True)
    robot = ET.parse(BASE / "robot.xml")
    for item in robot.findall("./asset/mesh"):
        if item.get("file"):
            fichier = (BASE / item.get("file")).resolve()
            item.set("file", Path(os.path.relpath(fichier, sortie)).as_posix())
    corps = robot.find(".//body[@name='dc15_a01_horn_dummy_3']")
    for geom in corps.findall("geom"):
        if geom.get("mesh") in ("dc15_a01_horn_dummy", "mp01062_stewart_arm_3"):
            corps.remove(geom)
    for nom, piece in pieces(variante).items():
        fichier = sortie / (nom + ".stl")
        exporter(fichier, piece)
        ET.SubElement(robot.find("asset"), "mesh", name=nom, file=fichier.name, scale=".001 .001 .001")
        ET.SubElement(corps, "geom", {"name":nom, "class":"visual", "type":"mesh", "mesh":nom,
                      "rgba":"0.05 0.55 0.75 1" if nom=="adaptateur" else "0.55 0.48 0.35 1"})
        if nom=="adaptateur":
            assert len(piece.decompose()) == 1
            if variante == "origine":
                exporter(ICI/"adaptateur-S3-40mm.stl", piece.translate([0, 0, 1.5]))
    if variante == VARIANTE_S3:
        from poche_dht import monter_cassette_avant
        monter_cassette_avant(robot, sortie)
    elif variante == "captif-coque":
        from poche_dht import reculer_couvercle
        reculer_couvercle(robot, sortie)
    robot.write(sortie/"robot.xml", encoding="utf-8")
    (sortie/"scene.xml").write_bytes((BASE/"scene.xml").read_bytes())
    return sortie


if __name__ == "__main__":
    construire()
