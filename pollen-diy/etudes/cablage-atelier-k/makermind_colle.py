"""MakerMind collé sur une bague démontable. Toutes les cotes sont en mm."""
from pathlib import Path
import shutil
import json
import xml.etree.ElementTree as ET

import manifold3d as md
import numpy as np
from scipy.spatial.transform import Rotation

from pied_galbe import CAD, lire
from cao import exporter

ASSETS = CAD / "pieces/atelier-k"
KIT = CAD.parent / "impression-mm/biellettes-aliexpress/prototype-chapes-K/coque-prototype"
CENTRE = np.array([-8.88156, 1.073433])
ANGLES = np.radians([110, 245, 342])
PLOTS = 28.7 * np.column_stack((np.cos(ANGLES), np.sin(ANGLES)))
EPAISSEUR_BAGUE = 2.
# Les plots d'origine finissent 1,4 mm sous l'avant du HP. Abaisser la
# portée de 1,6 mm pour conserver la face avant avec les 3 mm mesurés.
ABAISSEMENT = 1.6
JUPE_SOURCE = ASSETS / "34287d28bc5e-jupe-supports-K.stl"
NOMS = {"bague_HP_K": "bague-collage-45-K.stl", "jupe_K_125": "jupe-collage-K.stl",
        "geo-makermind": "makermind-50x20-K.stl"}


def disque(rayon, z, hauteur, xy=(0., 0.)):
    return md.Manifold.cylinder(hauteur, rayon, rayon, 160).translate((*xy, z))


def paire_audio():
    # Deux positions de soudure proposées sous le saladier à 16 mm de l’axe.
    # Prolonger la paire déjà étudiée jusqu’à ces points à l’intérieur du Ø45.
    directions = Rotation.from_euler("z", 42.5, degrees=True)
    depart_etude = json.loads(Path(__file__).with_name("paire-hp.json").read_bytes())
    lignes = []
    for y, suite in zip((-4.2, 4.2), depart_etude["lignes_mm"], strict=True):
        suite = np.asarray(suite) - [0, 0, 1.25]
        def point(r, z):
            return directions.apply([r, y, 0]) + [*CENTRE, z]
        t = np.linspace(0, 1, 21)[:, None]
        fin = suite[0]
        debut = ((1-t)**3 * point(16, 119.84) + 3*(1-t)**2*t * point(16, 112.6)
                 + 3*(1-t)*t**2 * point(29, fin[2]) + t**3 * fin)
        lignes.append(np.vstack([debut[:-1], suite]))
    return lignes


def produire():
    jupe = lire(JUPE_SOURCE)
    dessous = jupe.bounding_box()[5] - ABAISSEMENT - EPAISSEUR_BAGUE
    # Seuls les trois plots du HP dépassent cette cote dans la jupe source.
    jupe = jupe.trim_by_plane((0, 0, -1), -dessous)
    bague = disque(25, 0, EPAISSEUR_BAGUE)
    for xy in PLOTS:
        oreille = md.Manifold.batch_hull([disque(2.65, 0, EPAISSEUR_BAGUE, xy),
                                          disque(2, 0, EPAISSEUR_BAGUE, xy * 24/28.7)])
        bague = (bague + oreille) - disque(1.15, -1, 4, xy)
        jupe -= disque(.82, dessous-4, 5, CENTRE+xy)
    # Cercle circonscrit : au moins 45 mm entre deux facettes opposées.
    bague -= disque(22.5/np.cos(np.pi/160), -1, 4)
    portee = EPAISSEUR_BAGUE
    # Enveloppe conservatrice de la face avant. Les 3 mm de dépassement
    # incluent l'ensemble du profil avant, indépendamment de l'épaisseur du bord.
    haut_parleur = (disque(25, portee, 3) + disque(22.5, portee-10.26, 10.26)
                    + disque(11, portee-17, 6.74))
    for nom, forme in (("jupe_K_125", jupe), ("bague_HP_K", bague), ("geo-makermind", haut_parleur)):
        path = ASSETS / NOMS[nom]
        exporter(path, forme)
        solide = lire(path)
        if solide.status() != md.Error.NoError or len(solide.decompose()) != 1:
            raise ValueError(f"STL incorrect : {path}")
    bille = md.Manifold.sphere(1.3, 16)
    brins = []
    for ligne in paire_audio():
        points = [bille.translate(pt) for pt in ligne]
        brins.extend(md.Manifold.batch_hull([a,b]) for a,b in zip(points, points[1:]))
    cuivre_gaine = md.Manifold.batch_boolean(brins, md.OpType.Add)
    exporter(ASSETS / "paire-hp-colle.stl", cuivre_gaine)

    for nom in ("jupe_K_125", "bague_HP_K"):
        shutil.copyfile(ASSETS / NOMS[nom], KIT / NOMS[nom])


def configurer(robot):
    assets = robot.find("asset")
    corps = robot.find(".//body[@name='body_down_3dprint']")
    for nom, fichier in NOMS.items():
        assets.find(f"mesh[@name='{nom}']").set("file", "pieces/atelier-k/"+fichier)
    clip = corps.find("geom[@name='HP-clips']")
    if clip is not None:
        corps.remove(clip)
    clip_mesh = assets.find("mesh[@name='HP-clips']")
    if clip_mesh is not None:
        assets.remove(clip_mesh)
    jupe = corps.find("geom[@name='jupe_K_125']")
    origine = np.fromstring(jupe.get("pos"), sep=" ")
    rotation = Rotation.from_quat(np.roll(np.fromstring(jupe.get("quat"), sep=" "), -1))
    dessous = lire(JUPE_SOURCE).bounding_box()[5] - ABAISSEMENT - EPAISSEUR_BAGUE
    pos = origine + rotation.apply([*CENTRE, dessous])/1000
    for nom in ("bague_HP_K", "makermind"):
        geom = corps.find(f"geom[@name='{nom}']")
        geom.set("pos", " ".join(f"{n:.14g}" for n in pos))
        geom.set("quat", jupe.get("quat"))
    cable = "paire_hp_colle"
    if assets.find(f"mesh[@name='{cable}']") is None:
        ET.SubElement(assets, "mesh", name=cable, file="pieces/atelier-k/paire-hp-colle.stl", scale=".001 .001 .001")
        # La paire utilise le repère monde initial du montage en millimètres.
        origine_monde = origine - rotation.apply([0, 0, 60.459997])/1000
        ET.SubElement(corps, "geom", name=cable, mesh=cable, type="mesh", group="1", mass="0",
                      contype="0", conaffinity="0", quat=jupe.get("quat"),
                      pos=" ".join(map(str, origine_monde)), rgba=".25 .16 .12 1")
        milieu = np.mean(paire_audio(), axis=0)
        for cle, pt in zip(("debut","milieu","fin"), milieu[[0, len(milieu)//2, -1]]):
            ET.SubElement(corps, "site", name="audio_colle_"+cle, size=".0001", group="5",
                          rgba="0 0 0 0", pos=" ".join(map(str, origine_monde+rotation.apply(pt)/1000)))
    # Même vis M2 x 5 dans les mêmes avant-trous. Sa tête porte sur
    # l'oreille extérieure de la bague, à 28,7 mm de l'axe du HP.
    vis = corps.find("geom[@name='HP-vis']")
    vis.set("pos", "0 0 -0.00461")
    # Une coupe concentrique conserve les structures internes des pièces
    # monobloc dans la vue sans coque. Les STL d'impression restent entiers.
    for source, rayon in (("jupe_K_125", 72), ("logement_body_down_3dprint", 62)):
        nom = "inspection_" + source
        fichier = "pieces/atelier-k/" + nom + ".stl"
        section = lire(CAD / assets.find(f"mesh[@name='{source}']").get("file"))
        exporter(CAD / fichier, section ^ disque(rayon, -80, 180))
        if assets.find(f"mesh[@name='{nom}']") is None:
            ET.SubElement(assets, "mesh", name=nom, file=fichier, scale=".001 .001 .001")
            forme = corps.find(f"geom[@mesh='{source}']")
            attributs = {k: v for k, v in forme.attrib.items() if k in ("pos", "quat")}
            ET.SubElement(corps, "geom", **attributs, name=nom, mesh=nom, type="mesh",
                          group="5", mass="0", contype="0", conaffinity="0", rgba=".48 .5 .52 1")


if __name__ == "__main__":
    produire()
    xml = CAD / "robot-compact-k.xml"
    robot = ET.parse(xml)
    configurer(robot)
    robot.write(xml, encoding="utf-8", xml_declaration=True)
