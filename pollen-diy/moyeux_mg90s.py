"""Interface commune entre la pastille Pollen et le palonnier double court du MG90S.

Repère du rotor en millimètres. Z croît de la pastille vers le carter.
"""
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

import numpy as np

from cao import M, cyl, exporter, union
from verifier import solide

ICI = Path(__file__).resolve().parent
DOSSIER = ICI / "pieces" / "fixations"
NOM = "antenna_interface_3dprint"


def pieces():
    facettes = np.dtype([("n", "<f4", 3), ("p", "<f4", (3, 3)), ("a", "<u2")])
    triangles = np.fromfile(ICI / "pieces/platine/pastille_antenne_repli.stl",
                            dtype=facettes, offset=84)["p"].reshape(-1, 3)
    cap = solide(triangles, np.arange(len(triangles)).reshape(-1, 3))
    interface = cyl(0, 0, 8.25, -5.60, -.65)
    for dx, dy in [(0, 0), (.16, 0), (-.16, 0), (0, .16), (0, -.16)]:
        interface -= cap.translate((dx, dy, 0))

    # Palonnier du commerce, entraxe des trous 11 mm. L'alésage représente
    # l'enveloppe des cannelures. Le couple est transmis par le palonnier livré.
    ailes = M.batch_hull([cyl(x, 0, 2.45, -.65, 1.05) for x in (-5.5, 5.5)])
    palonnier = ailes + cyl(0, 0, 3.4, -.65, 3.85)
    palonnier -= cyl(0, 0, 2.4, 1.05, 3.86) + cyl(0, 0, 1.05, -.66, 1.06)
    metal = [cyl(0, 0, 2.20, -2.05, -.65)]  # tête de la vis d'origine
    for x in (-5.5, 5.5):
        palonnier -= cyl(x, 0, 1.05, -.66, 1.06)
        interface -= cyl(x, 0, 1.12, -6, -.60) + cyl(x, 0, 2.10, -6, -2.60)
        interface -= M.cylinder(1, 2.10, 1.1, 64).translate((x, 0, -2.60))
        tete = M.cylinder(1, 2, 1, 64).translate((x, 0, -2.60))
        ecrou = M.cylinder(1.6, 4 / np.sqrt(3), 4 / np.sqrt(3), 6).rotate((0, 0, 30)).translate((x, 0, 1.05))
        metal.append(tete + cyl(x, 0, 1, -1.60, 3.40) + ecrou)

    # La vis M2 de la pastille porte à Z=-8,30. Une longueur utile de 5,50
    # traverse les 1,6 mm d'écrou et dégage la tête de la vis du servo.
    interface -= cyl(0, 0, 1.13, -6, -.60)
    interface -= M.cylinder(5, 4.16 / np.sqrt(3), 4.16 / np.sqrt(3), 6).translate((0, 0, -4.55))
    interface -= cyl(0, 0, 2.55, -2.50, -.60)
    ecrou_cap = M.cylinder(1.6, 4 / np.sqrt(3), 4 / np.sqrt(3), 6).translate((0, 0, -4.55))
    metal.append(cyl(0, 0, 1.9, -9.8, -8.3) + cyl(0, 0, 1, -8.3, -2.8) + ecrou_cap)
    return {NOM: interface, "palonnier_court_antenne": palonnier, "visserie_moyeu_antenne": union(metal)}


def appliquer(xml):
    formes = pieces()
    if len(formes[NOM].decompose()) != 1:
        raise ValueError("Interface du moyeu déconnectée")
    for nom, forme in formes.items():
        exporter(DOSSIER / (nom + ".stl"), forme)
    shutil.copyfile(DOSSIER / (NOM + ".stl"), ICI.parent / "impression-mm/communes" / (NOM + ".stl"))
    equiper_xml(xml, DOSSIER.relative_to(ICI))


def equiper_xml(xml, dossier):
    assets = xml.find("asset")
    for nom in (NOM, "palonnier_court_antenne", "visserie_moyeu_antenne"):
        path = dossier / (nom + ".stl")
        asset = assets.find(f"mesh[@name='{nom}']")
        if asset is None:
            asset = ET.SubElement(assets, "mesh", name=nom)
        asset.set("file", path.as_posix())
        asset.set("scale", ".001 .001 .001")
    for side in ("left", "right"):
        rotor = next(b for b in xml.iter("body") if b.find(f"joint[@name='{side}_antenna']") is not None)
        horn = rotor.find("geom[@mesh='dc15_a01_horn_dummy']")
        if horn is not None:
            rotor.remove(horn)
        iface = rotor.find(f"geom[@mesh='{NOM}']")
        iface.set("pos", "0 0 0")
        iface.set("quat", "1 0 0 0")
        for nom in ("palonnier_court_antenne", "visserie_moyeu_antenne"):
            if rotor.find(f"geom[@mesh='{nom}']") is None:
                ET.SubElement(rotor, "geom", mesh=nom, attrib={"class": "visual",
                              "rgba": ".2 .2 .2 1" if nom.startswith("palonnier") else ".55 .55 .55 1"})



if __name__ == "__main__":
    path = ICI / "reachy_pollen_fixations-options.xml"
    xml = ET.parse(path)
    appliquer(xml)
    ET.indent(xml)
    xml.write(path, encoding="utf-8", xml_declaration=True)
