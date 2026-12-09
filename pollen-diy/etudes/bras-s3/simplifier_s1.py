"""Tester un bras S1 rectiligne sur le compartiment distribué de 28 mm."""
import json
import os
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

import numpy as np
from controle import balayage
from profil_s1 import charger, reperes_bras, rotations
from six_biellettes import compact, inertie
from seuil_compartiment import bas, nom_etage
from poche_dht import lire_stl
from verifier import geometrie


ORIGINE = nom_etage(28) / "stl-distribues"
DEST = ORIGINE.parent / "s1-simplifie-m3x14-recul-1.6"
RECUL_MM = 1.6


def construire():
    bras = compact(15, 1, 1, ecrou_standard=True, decalage_bille=-RECUL_MM)["adaptateur"]
    # Dresser la face en contact avec le palonnier fourni, sans entamer les fraisures M2.
    return bras - bas.boite([-12, -14, -8], [8.22, 14, 2.50])


def comparer(c, bras):
    corps = c.m.body("dc15_a01_horn_dummy").id
    resultats = {}
    for phase, (rs,ts) in c.phases.items():
        rot, pos = reperes_bras(c, phase)
        proches = {}
        for g in c.geoms:
            if c.m.geom_bodyid[g] == corps:
                continue
            inv = rs[:,g].transpose(0,2,1)
            forme = c.shapes[g]
            mesure = balayage(bras, forme, inv@rot, (inv@(pos-ts[:,g])[:,:,None])[:,:,0],
                              np.array(forme.bounding_box()), 6.)
            if mesure and mesure["pose"] is not None:
                proches[c.names[g]] = mesure
        resultats[phase] = proches
        print(phase, sorted((v["min_borne_mm"],k) for k,v in proches.items())[:12],flush=True)
    return resultats


def essai(dest=DEST, bras=None):
    dest.mkdir(exist_ok=True)
    if bras is None:
        bras = construire()
    xml = ET.parse(ORIGINE / "robot.xml")
    for a in xml.findall("./asset/*[@file]"):
        a.set("file", Path(os.path.relpath(ORIGINE / a.get("file"), dest)).as_posix())
    asset = xml.find("./asset/mesh[@name='S1_adaptateur']")
    precedent = lire_stl(dest / asset.get("file"))

    embase = xml.find(".//body[@name='dc15_a01_horn_dummy']")
    for el in (embase.find("body[@name='stewart_link_rod']"), embase.find("geom[@mesh='stewart_link_ball']")):
        position = np.fromstring(el.get("pos"), sep=" ")
        position[2] -= RECUL_MM / 1000
        el.set("pos", " ".join(map(str, position)))
    for ident in ("S1_ecrou_m3", "S1_vis_m3x14_5"):
        item = xml.find(f"./asset/mesh[@name='{ident}']")
        forme = lire_stl(dest / item.get("file"))
        if ident == "S1_vis_m3x14_5":
            zmin = forme.bounding_box()[2]
            forme -= bas.boite([34, -6, zmin-1], [46, 6, zmin+.5])
        nom = ident + "-recule.stl"
        bas.exporter(dest / nom, forme.translate([0, 0, -RECUL_MM]))
        item.set("file", nom)
    bas.exporter(dest/"adaptateur-S1-40mm.stl",bras)
    nouveau = lire_stl(dest/"adaptateur-S1-40mm.stl")
    assert len(nouveau.decompose()) == 1
    asset.set("file","adaptateur-S1-40mm.stl")
    path = dest/"robot.xml"
    xml.write(path,encoding="utf-8")
    shutil.copyfile(ORIGINE/"scene.xml",dest/"scene.xml")
    scene = str((dest/"scene.xml").resolve())
    m = bas.mj.MjModel.from_xml_path(scene)
    b = m.body("dc15_a01_horn_dummy").id
    masses = []
    for g in np.flatnonzero(m.geom_bodyid==b):
        sommets, faces = geometrie(m,g)
        densite = {"S1_adaptateur":1240,"S1_palonnier_fourni":1140}.get(m.geom(g).name,7850)
        masses.append((sommets@rotations(m.geom_quat[g]).T + 1000*m.geom_pos[g], faces, densite))
    elem = xml.find(".//body[@name='dc15_a01_horn_dummy']/inertial")
    elem.attrib.update(inertie(masses))
    xml.write(path,encoding="utf-8")
    poses, repos, bilan = [], [], {}
    bas.verifier(poses,True,scene,bilan,repos,pose_video=True)
    i,j = bilan["debut_descente"],bilan["debut_reveil"]
    np.savez(dest/"cycle-essai.npz",descente=poses[i:j],repos=repos,reveil=poses[j:])
    c = charger(dest)
    resultats = comparer(c,nouveau)
    rapport = dict(cycle=bilan,volume_mm3=[precedent.volume(),nouveau.volume()],
                   jeux=resultats)
    embase = lire_stl(dest/xml.find("./asset/mesh[@name='S1_palonnier_fourni']").get("file"))
    rapport["intersection_palonnier_mm3"] = abs((nouveau^embase).volume())
    visserie = bas.union(lire_stl(dest / xml.find(f"./asset/mesh[@name='{nom}']").get("file"))
                        for nom in ("S1_ecrou_m3", "S1_vis_m3x14_5"))
    rapport["visserie_commune"] = comparer(c, visserie)
    (dest/"controle.json").write_text(json.dumps(rapport,indent=2)+"\n","utf8")


if __name__ == "__main__":
    essai()
