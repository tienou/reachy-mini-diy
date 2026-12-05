"""Construire l'étude d'implantation sur la cinématique originale de Pollen."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

ICI = Path(__file__).resolve().parent
DEPOT = ICI.parent
COULEUR = ".10 .43 .42 1"
ALIMENTATION = ".82 .39 .12 1"


def texte(x):
    return " ".join(f"{n:.10g}" for n in np.ravel(x))


def quaternion(r):
    q = np.empty(4)
    mj.mju_mat2Quat(q, np.ascontiguousarray(r).ravel())
    return texte(q)


def construire(source):
    description = source / "reachy_mini.xml"
    attendu = 'efd7e49d4288e5ef53945771a1f116584aa2c8b89721b725d5d77da9f0fcbf46'
    if sha256(description.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != attendu:
        raise ValueError('Utiliser la description Pollen de la révision 77e6fbcb2c7e7486698359ff9f907721aee5cb08')
    arbre = ET.parse(description)
    racine = arbre.getroot()
    contact = racine.find("contact")
    if contact is not None and not len(contact):
        racine.remove(contact)
    racine.set("model", "reachy_pollen_diy_implantation")
    racine.find("compiler").set("meshdir", ".")
    asset = racine.find("asset")
    officiel = mj.MjModel.from_xml_path(str(source / "scene.xml"))
    d = mj.MjData(officiel)
    mj.mj_forward(officiel, d)

    # Supprimer les représentations du matériel remplacé. Les inerties explicites
    # de la référence restent utiles pour son cycle témoin, pas pour dimensionner un MG90S.
    remplaces = ("dc15_a01_case_", "dc15_a01_led_", "phs_", "b3b_", "bts2_")
    for parent in racine.iter("body"):
        for geo in list(parent.findall("geom")):
            nom = geo.get("mesh", "")
            if nom.startswith(remplaces) or nom in {"arducam", "pp01102_arducam_carter",
                    "m12_fisheye_lens_1_8mm", "5w_speaker", "bearing_85x110x13"}:
                parent.remove(geo)
    utilises = {g.get("mesh") for g in racine.iter("geom")}
    for el in list(asset.findall("mesh")):
        fichier = Path(el.get("file"))
        nom = el.get("name", fichier.stem)
        if nom not in utilises:
            asset.remove(el)
            continue
        dest = ICI / "maillages-pollen" / fichier
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / "assets" / fichier, dest)
        el.set("name", nom)
        el.set("file", dest.relative_to(ICI).as_posix())

    # Positions des neuf axes et de la caméra dans le modèle numérique du matériel acheté.
    sim = DEPOT / "simulation"
    base = mj.MjModel.from_xml_path(str(sim / "reachy_105.xml"))
    db = mj.MjData(base)
    mj.mj_forward(base, db)
    elements = ET.parse(sim / "reachy_105.xml")
    def parent_xml(nom):
        return racine.find(f".//worldbody//body[@name='{nom}']")
    def geom(nom, parent, R, P, **options):
        b = d.body(parent)
        inv = b.xmat.reshape(3, 3).T
        return ET.SubElement(parent_xml(parent), "geom", name=nom, pos=texte(inv @ (P-b.xpos)),
                             quat=quaternion(inv @ R), group="1", mass="0", contype="0",
                             conaffinity="0", **options)
    def mesh_local(nom, fichier):
        ET.SubElement(asset, "mesh", name=nom, scale=".001 .001 .001",
                      file=Path(os.path.relpath(fichier, ICI)).as_posix())
    torse = "body_down_3dprint"
    tete = "xl_330"
    pied = "body_foot_3dprint"
    identite = np.eye(3)
    def aligner(nom, parent, R, P):
        g = base.geom(nom).id
        j = base.geom_dataid[g]
        mat = np.empty(9)
        mj.mju_quat2Mat(mat, base.mesh_quat[j])
        axes = db.geom_xmat[g].reshape(3, 3) @ mat.reshape(3, 3).T
        centre = db.geom_xpos[g] - axes @ base.mesh_pos[j]
        fichier = elements.find(f"asset/mesh[@name='{nom}']").get("file")
        mesh_local(nom, sim / fichier)
        geom(nom, parent, R@axes, R@centre+P, type="mesh", mesh=nom, rgba=COULEUR)

    axes = [(f"mg90s_stewart_{i}", f"stewart_{i}", torse) for i in range(1, 7)]
    axes += [(f"mg90s_antenna_{s}", f"{s}_antenna", tete) for s in ("right","left")]
    axes += [("mg90s_yaw", "yaw_body", pied), ("bearing_6012zz", "yaw_body", pied)]
    for nom, joint, parent in axes:
        src = db.body(base.joint(joint).bodyid.item())
        dst = d.body(officiel.joint(joint).bodyid.item())
        R = dst.xmat.reshape(3,3) @ src.xmat.reshape(3,3).T
        aligner(nom, parent, R, d.joint(joint).xanchor - R @ db.joint(joint).xanchor)
    src, dst = db.site("head"), d.site("head")
    R = dst.xmat.reshape(3,3) @ src.xmat.reshape(3,3).T
    aligner("ov4689_camera", tete, R, dst.xpos-R@src.xpos)
    # Repère du corps à lacet nul, en mm. Les volumes incluent les prises.
    def boite(nom, centre, cotes, rot=identite, couleur=COULEUR):
        geom(nom, torse, rot, np.asarray(centre)/1000, type="box",
             size=texte(np.asarray(cotes)/2000), rgba=couleur)
    pi = np.array([-1.5, 10.7, 46.])
    orient = Rotation.from_euler("z", 120, degrees=True).as_matrix()
    for nom, offset, dims in [
        ("pi4_pcb", (0,0,0), (85,56,4)), ("pi4_ports", (33,0,7), (22,54,18)),
        ("pi4_fiches", (51,9,7), (15,36,16)), ("pi4_usbc", (-32,-32,3), (14,12,8)),
        ("pi4_gpio", (-10,24,5), (52,6,9)), ("pi4_composants", (0,0,3), (42,30,6))]:
        boite(nom, pi + orient @ offset, dims, orient)
    boite("servo2040_cablee", (-10,0,106), (74,46,26))
    boite("henge", (-18,0,131.5), (64,38,19), couleur=ALIMENTATION)
    boite("henge_connectique", (-18,0,131.5), (70,16,20), couleur=ALIMENTATION)
    geom("hp_5w_gabarit", torse, identite, np.array([0,0,.077]), type="cylinder",
         size=".025 .012", rgba=".22 .24 .25 1")
    # Les deux cartes, le XIAO et la nappe sont solidaires de la tête.
    for nom in ("flex_circular4", "flex_xiao", "nappe_flex"):
        mesh_local(nom, ICI / "gabarits" / (nom+".stl"))
        geom(nom, tete, dst.xmat.reshape(3,3), dst.xpos, type="mesh",
             mesh=nom, rgba=".72 .52 .12 1" if nom=="nappe_flex" else COULEUR)
    ET.indent(arbre)
    arbre.write(ICI / "reachy_pollen_reference.xml", encoding="utf-8", xml_declaration=True)
    scene = ET.parse(source/"scene.xml")
    scene.find("include").set("file", "reachy_pollen_reference.xml")
    scene.write(ICI / "scene-reference.xml", encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mjcf_pollen", type=Path)
    construire(parser.parse_args().mjcf_pollen)
