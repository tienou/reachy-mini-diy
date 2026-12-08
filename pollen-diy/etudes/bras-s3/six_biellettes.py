"""Adaptateurs à entraxe de 40 mm pour les six branches Pollen sur MG90S."""
import json
import os
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np

from adapter import CAO, VARIANTE_S3, cyl, hexagone, pieces
from cao import M, exporter, union
from encoche import cordon
from verifier import geometrie, mj, verifier
from platine import placer


def compact(angle, hauteur, deport, *, ecrou_standard=False, decalage_bille=0., ecrou_bas=False):
    """Palonnier double raccourci, perçages M2 à ±5,5 mm et poche M3 ouverte dessous."""
    materiel = pieces(VARIANTE_S3, angle_embase=angle, pas_aile=5.5)
    centre = cyl(0, 0, 4.2, 2.5, 4.8)
    ailes = M.batch_hull([centre, cyl(5.5, 0, 2.8, 2.5, 4.8),
                         cyl(-5.5, 0, 2.5, 2.5, 4.8)]).rotate((0, 0, angle))
    pied = cyl(7, deport, 2.85, 2.5, 4.8)
    milieu = cyl(17, deport, 2.9, hauteur-.15, hauteur+3.05)
    bout = cyl(32, 0, 2.75, hauteur-.3, hauteur+2.9).translate((0, 0, decalage_bille))
    poche = hexagone(40, 8, -1.3 if ecrou_standard else -2.05, .95)
    haut_poche = hexagone(40, 8, .85, .95)
    if ecrou_bas:
        poche = hexagone(40, 7.7, -.60, 1.5)
        haut_poche = hexagone(40, 7.7, 1.4, 1.5)
    portee = cyl(40, 0, 2.25, 1.4, 2)
    def decaler(piece):
        return piece.translate((0, 0, decalage_bille))
    poche, haut_poche, portee = map(decaler, (poche, haut_poche, portee))
    profils = (centre, pied, milieu, bout, poche)
    bras = union([ailes, *(M.batch_hull([a, b]) for a, b in zip(profils, profils[1:])),
                  M.batch_hull([haut_poche, portee])])
    siege = .9 if ecrou_bas else .5
    percages = [decaler(hexagone(40, 5.85, -5, siege)), decaler(cyl(40, 0, 1.6, .4, 8)),
                cyl(0, 0, 2.75, -1, 8)]
    for x in (-5.5, 5.5):
        tete = M.cylinder(1, 1, 2, 72).translate((x, 0, 3.8))
        percages.append(union([cyl(x, 0, 1.1, -3, 8), tete]).rotate((0, 0, angle)))
    materiel["adaptateur"] = bras - union(percages)
    vis = materiel.pop("vis_m3x18")
    if ecrou_bas:
        del materiel["ecrou_frein_m3"]
        materiel["ecrou_bas_m3"] = decaler(hexagone(40, 5.5, -.9, .9) - cyl(40, 0, 1.5, -1, 1))
        materiel["vis_m3x13_5"] = decaler(vis - cyl(40, 0, 5, -12, -1.65))
    elif ecrou_standard:
        del materiel["ecrou_frein_m3"]
        materiel["ecrou_m3"] = decaler(hexagone(40, 5.5, -1.9, .5) - cyl(40, 0, 1.5, -2, .6))
        materiel["vis_m3x14_5"] = decaler(vis - cyl(40, 0, 5, -12, -2.65))
    else:
        materiel["ecrou_frein_m3"] = materiel["ecrou_frein_m3"].translate((0, 0, .2))
        materiel["vis_m3x16"] = decaler(vis - cyl(40, 0, 5, -12, -4.15))
        materiel["ecrou_frein_m3"] = decaler(materiel["ecrou_frein_m3"])
    return materiel


DECALAGE_S4_MM = -2.4


def montage(numero):
    if numero == 3:
        return pieces(VARIANTE_S3)
    if numero == 4:
        return compact(0, -.65, -.65, ecrou_bas=True, decalage_bille=DECALAGE_S4_MM)
    if numero == 1:
        return compact(15, 1, 1, ecrou_standard=True)
    if numero in (2, 5, 6):
        return compact(15, 1, 1)
    raise ValueError(f"Branche inconnue : {numero}")


def pieces_archivees(sortie, modele, corps, numero):
    """Relire les STL réellement liés à la scène sauvegardée."""
    from poche_dht import lire_stl
    prefixe = f"S{numero}_"
    noms = [modele.geom(g).name for g in range(modele.ngeom) if modele.geom_bodyid[g] == corps]
    return {nom[len(prefixe):]: lire_stl(sortie / (nom+".stl"))
            for nom in noms if nom and nom.startswith(prefixe)}


def montage_platine(sortie, robot, modele, donnees):
    """Chanfrein sur l'envers du seul support de carte voisin de la biellette 4."""
    from poche_dht import lire_stl
    pied = donnees.body("body_down_3dprint")
    rotation = pied.xmat.reshape(3, 3).T
    vers_corps = np.c_[rotation, -1000*rotation@pied.xpos]
    nom = "platine_henge_servo"
    asset = robot.find(f"asset/mesh[@name='{nom}']")
    origine = lire_stl((sortie/asset.get("file")).resolve())
    geo = robot.find(f".//geom[@name='{nom}']")
    assert np.allclose(np.fromstring(geo.get("pos"), sep=" "), 0)
    assert np.allclose(np.fromstring(geo.get("quat"), sep=" "), (1, 0, 0, 0))
    contour = [(-37,-6), (-37,-2.6), (-31,-2.6), (-25,-4.35), (-25,-6)]
    fraise = M.hull_points(np.array([[x,y,z] for x,z in contour for y in (11,26)]))
    def dans_corps(forme):
        return placer("servo", forme).transform(vers_corps)
    platine = origine - dans_corps(fraise)
    x, y = -28.3, 18.3
    bague = dans_corps(cyl(x,y,2.4,-2.55,-.05) - cyl(x,y,1.15,-3,0))
    volume_enleve = origine.volume()-platine.volume()
    matiere = (bague ^ platine).volume()/bague.volume()
    if not (32 < volume_enleve < 38 and matiere > .98 and len(platine.decompose()) == 1):
        raise ValueError(f"Siège à vérifier : chanfrein {volume_enleve:.2f} mm³, bague {matiere:.3f}")
    path = sortie/"platine-chanfrein-S4.stl"
    exporter(path, platine)
    asset.set("file", path.name)
    # La tête (Ø5 × 2 mm) et le filet sont des enveloppes pleines.
    # Vis M2,5 × 4 sous tête sur PCB de 1,6 mm : engagement de 2,4 mm.
    vis = dans_corps(cyl(x,y,1.25,-2.4,1.6)+cyl(x,y,2.5,1.6,3.6))
    exporter(sortie/"vis-carte-S4.stl", vis)
    ET.SubElement(robot.find("asset"), "mesh", name="vis_carte_S4", file="vis-carte-S4.stl", scale=".001 .001 .001")
    ET.SubElement(robot.find(".//body[@name='body_down_3dprint']"), "geom", name="vis_carte_S4",
                  type="mesh", mesh="vis_carte_S4", mass="0", group="1", contype="0", conaffinity="0")
    (sortie/"chanfrein.json").write_text(json.dumps(dict(volume_enleve_mm3=volume_enleve,
            bague_preservee_fraction=matiere, solides=len(platine.decompose())), indent=2)+"\n","utf8")


def inertie(composants):
    """Intégrales volumiques de tétraèdres orientés, coordonnées en m et masses en kg."""
    masse, moment, second = 0., np.zeros(3), np.zeros((3, 3))
    for sommets, faces, densite in composants:
        t = sommets[faces].astype(float) / 1000
        dm = densite * np.einsum("ni,ni->n", t[:, 0], np.cross(t[:, 1], t[:, 2])) / 6
        if dm.sum() <= 0:
            raise ValueError("Maillage sans volume orienté positif")
        s = t.sum(axis=1)
        masse += dm.sum()
        moment += (dm @ s) / 4
        second += (np.einsum("n,ni,nj->ij", dm, s, s) +
                   np.einsum("n,nki,nkj->ij", dm, t, t)) / 20
    centre = moment / masse
    cov = second - masse * np.outer(centre, centre)
    tenseur = np.eye(3) * np.trace(cov) - cov
    if np.min(np.linalg.eigvalsh(tenseur)) <= 0:
        raise ValueError("Inertie non physique")
    fmt = lambda valeurs: " ".join(f"{n:.12g}" for n in valeurs)
    return dict(pos=fmt(centre), mass=fmt([masse]),
                fullinertia=fmt(tenseur[[0, 1, 2, 0, 0, 1], [0, 1, 2, 1, 2, 2]]))


def construire(sortie):
    sortie.mkdir(parents=True, exist_ok=True)
    scene = ET.parse(CAO / "scene-fixations-options.xml")
    inclusion = scene.find("include")
    robot = ET.parse(CAO / inclusion.get("file"))
    inclusion.set("file", "robot.xml")
    assets = robot.find("asset")
    for asset in assets.findall("*[@file]"):
        asset.set("file", Path(os.path.relpath(CAO / asset.get("file"), sortie)).as_posix())
    torse = robot.find(".//body[@name='body_down_3dprint']")
    modele = mj.MjModel.from_xml_path(str(CAO / "scene-fixations-options.xml"))
    donnees = mj.MjData(modele)
    mj.mj_forward(modele, donnees)
    montage_platine(sortie, robot, modele, donnees)
    repere = donnees.body("body_down_3dprint")
    rotation = repere.xmat.reshape(3, 3).T
    plan = json.loads((CAO.parent / "impression-mm/passage-dht22/fil-dht22.json").read_bytes())
    gaine = cordon(np.array(plan["points_avec_extremites_mm"]), plan["rayon_enveloppe_mm"])
    exporter(sortie / "fil.stl", gaine.transform(np.c_[rotation, -1000*rotation@repere.xpos]))
    ET.SubElement(assets, "mesh", name="fil_option_dht22", file="fil.stl", scale=".001 .001 .001")
    ET.SubElement(torse, "geom", name="fil_option_dht22", type="mesh", mesh="fil_option_dht22",
                  group="1", mass="0", contype="0", conaffinity="0")
    for i in range(1, 7):
        suffixe = "" if i == 1 else f"_{i}"
        bras = robot.find(f".//body[@name='dc15_a01_horn_dummy{suffixe}']")
        bras.remove(bras.find("inertial"))
        mobile = donnees.body(bras.get("name"))
        id_bille = next(g for g in range(modele.ngeom) if modele.geom_bodyid[g] == mobile.id
                        and modele.mesh(modele.geom_dataid[g]).name == "stewart_link_ball")
        v, f = geometrie(modele, id_bille)
        monde = v @ donnees.geom_xmat[id_bille].reshape(3, 3).T
        local = (monde + 1000*(donnees.geom_xpos[id_bille]-mobile.xpos)) @ mobile.xmat.reshape(3, 3)
        delta = np.array([0., 0., DECALAGE_S4_MM if i == 4 else 0.])
        composants = [(local+delta, f, 7850)]
        if i == 4:
            articulation = bras.find("body[@name='stewart_link_rod_4']")
            articulation.set("pos", " ".join(map(str, np.fromstring(articulation.get("pos"), sep=" ")+delta/1000)))
        for g in bras.findall("geom"):
            if g.get("mesh") == "stewart_link_ball":
                g.set("density", "7850")
                if i == 4:
                    g.set("pos", " ".join(map(str, np.fromstring(g.get("pos"), sep=" ")+delta/1000)))
            else:
                bras.remove(g)
        for nom, solide in montage(i).items():
            ident = f"S{i}_{nom}"
            exporter(sortie / (ident+".stl"), solide)
            ET.SubElement(assets, "mesh", name=ident, file=ident+".stl", scale=".001 .001 .001")
            densite = {"adaptateur": "1240", "palonnier_fourni": "1140"}.get(nom, "7850")
            ET.SubElement(bras, "geom", {"name":ident, "class":"visual", "mesh":ident, "density":densite})
            maille = solide.to_mesh()
            composants.append((maille.vert_properties[:, :3], maille.tri_verts, float(densite)))
        ET.SubElement(bras, "inertial", inertie(composants))
    robot.write(sortie/"robot.xml", encoding="utf-8")
    scene.write(sortie/"scene.xml", encoding="utf-8")
    return sortie/"scene.xml"


def cycle(sortie):
    scene = construire(sortie)
    poses, repos, bilan = [], [], {}
    verifier(poses, True, str(scene.resolve()), bilan, repos, pose_video=True)
    i, j = bilan["debut_descente"], bilan["debut_reveil"]
    np.savez(sortie/"poses.npz", descente=poses[i:j], repos=repos, reveil=poses[j:])
    (sortie/"cycle.json").write_text(json.dumps(bilan, ensure_ascii=False, indent=2)+"\n", "utf8")


if __name__ == "__main__":
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sortie", type=Path)
    cycle(cli.parse_args().sortie.resolve())
