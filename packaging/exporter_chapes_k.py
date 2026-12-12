"""Transporte la scène de contrôle AliExpress et ses relevés dans l'Atelier."""
from pathlib import Path
import hashlib
import shutil
import sys
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / "pollen-diy"
TAG = "controle-cou-incline-chapes-reglables-bas-0-haut-1.65-bras-3.2-bille-6-cale-0.4"
SOURCE = ROOT / "build/variante-rotation/empilage/montage-1/fixations-et-boucle"
MESURES = ROOT / "build/analyse-chapes-K" / TAG
SORTIE = CAD / "pieces/atelier-k"


def scene(robot=None, source=SOURCE, suffixe="chapes-k"):
    if robot is None:
        robot = ET.parse(SOURCE / (TAG + "-robot.xml"))
    assets = robot.find("asset")
    utilises = {g.get("mesh") for g in robot.iter("geom")}
    SORTIE.mkdir(parents=True, exist_ok=True)
    connus = {}
    for a in ET.parse(CAD / "reachy_pollen_fixations-options.xml").findall("asset/*[@file]"):
        fichier = CAD / a.get("file")
        connus[hashlib.sha256(fichier.read_bytes()).digest()] = fichier
    for a in list(assets):
        if a.tag == "mesh" and a.get("name") not in utilises:
            assets.remove(a)
        elif a.get("file"):
            fichier = (source / a.get("file")).resolve()
            cle = hashlib.sha256(fichier.read_bytes()).digest()
            cible = connus.get(cle)
            if fichier.is_relative_to(CAD) and not fichier.is_relative_to(CAD / "etudes"):
                cible = fichier
            if cible is None:
                cible = SORTIE / (cle.hex()[:12] + "-" + fichier.name)
                shutil.copyfile(fichier, cible)
                connus[cle] = cible
            a.set("file", cible.relative_to(CAD).as_posix())
    for g in robot.iter("geom"):
        nom = g.get("name", "")
        if nom.startswith("bielle_"):
            g.set("rgba", ".62 .65 .67 1" if nom.endswith("_tige") else ".19 .21 .23 1")
        elif nom.startswith("K_"):
            g.set("rgba", ".54 .56 .58 1")
        elif nom.endswith("_adaptateur"):
            g.set("rgba", ".20 .23 .25 1")
        elif nom == "couvercle_etage" or g.get("mesh") == "logement_body_down_3dprint":
            g.set("material", "body_down_3dprint_material")
    decor = ET.parse(CAD / "scene-fixations-options.xml")
    if suffixe == "compact-k":
        assets.find("mesh[@name='essai_8']").set("file", "pieces/atelier-k/pied-galbe-19mm.stl")
        ET.SubElement(assets, "material", name="pied_noir_fixe", rgba=".11 .115 .12 1")
        robot.find(".//geom[@name='pied_etude']").set("material", "pied_noir_fixe")
        # Le dessous du pied K rehaussé est à −21,2 mm dans le repère du mécanisme.
        decor.find("worldbody/geom[@name='floor']").set("pos", "0 0 -0.0192")
    decor.find("include").set("file", f"robot-{suffixe}.xml")
    decor.write(CAD / f"scene-{suffixe}.xml", encoding="utf-8", xml_declaration=True)
    robot.write(CAD / f"robot-{suffixe}.xml", encoding="utf-8", xml_declaration=True)


def mouvements(source=SOURCE / (TAG + ".xml"), mesures=MESURES, nom_fichier="mouvements.npz"):
    sys.path.insert(0, str(CAD))
    from faisceau import mesurer

    modele = mj.MjModel.from_xml_path(str(source))
    donnees = mj.MjData(modele)
    mj.mj_forward(modele, donnees)
    guides = np.array([[46.15,35.94,106.65], [45.15,42.14,113.35], [44.40,49.37,121.89]])
    guides += 1000 * donnees.body("body_down_3dprint").xpos - [-.000245997, 0, 34.8]
    compact = nom_fichier == "mouvements-compact.npz"
    az, el = np.deg2rad([149.392, -13.883] if compact else [140, -16])
    direction = [np.cos(az)*np.cos(el), np.sin(az)*np.cos(el), np.sin(el)]

    class TracesSeules:
        def relever(self, *args):
            pass

        def resultat(self):
            return {}

    with np.load(mesures / "poses.npz") as poses:
        traces = {"descente": np.vstack((poses["descente"], poses["repos"][-1])),
                  "levee": poses["reveil"]}
        for nom in ("oui+", "oui-", "non+", "non-", "curiosite+", "curiosite-"):
            with np.load(mesures / (nom + ".npz")) as archive:
                traces[nom] = archive["poses"][:105:2]
    for nom, poses in list(traces.items()):
        courbes = []
        bilan = mesurer(modele, poses, libre=153.2 if compact else 167, cartes=True, surfaces=TracesSeules(),
                        reprise_corps=guides, direction_boucle=direction,
                        points_boucle=(.259,.694,.862) if compact else (.352,.801,.791),
                        enregistrer_courbe=courbes.append)
        if bilan["poses_impossibles"] or len(courbes) != len(poses):
            raise ValueError(f"Faisceau incomplet pendant {nom}")
        traces["cable_" + nom] = np.asarray(courbes, dtype=np.float32)
    np.savez_compressed(SORTIE / nom_fichier, **traces)


if __name__ == "__main__":
    scene()
    mouvements()
