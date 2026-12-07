"""Rejouer les neuf MG90S avec les deux enveloppes cotées attachées au pied."""
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from verifier_implantations import DOSSIER, ICI, mj
from verifier import verifier


def construire_scene(dossier, pose):
    scene = ET.parse(ICI / "scene-fixations-options.xml")
    include = scene.find("include")
    robot = ET.parse(ICI / include.get("file"))
    for mesh in robot.findall("./asset/mesh[@file]"):
        mesh.set("file", str((ICI / mesh.get("file")).resolve()))
    robot.find("compiler").set("meshdir", ".")
    pied = robot.find(".//body[@name='body_foot_3dprint']")
    for geom in list(pied.findall("geom")):
        if geom.get("mesh", "").startswith(("platine-amovible-fusible-", "porte-fusible-")):
            pied.remove(geom)
    modele = mj.MjModel.from_xml_path(str(ICI / "scene-fixations-options.xml"))
    d = mj.MjData(modele)
    mj.mj_forward(modele, d)
    base = d.body("body_foot_3dprint")
    inclinaison, lacet = np.radians([pose["inclinaison_deg"], pose.get("lacet_deg",0)])
    for signe, nom in [(1,"F1"),(-1,"F2")]:
        centre = np.array([pose["centre_x_mm"], signe*pose["decalage_y_mm"], pose["centre_z_mm"]])
        direction = np.array([np.cos(inclinaison)*np.cos(lacet),
                              signe*np.cos(inclinaison)*np.sin(lacet), np.sin(inclinaison)])
        for index,(length, diameter) in enumerate(pose["troncons_longueur_diametre_mm"]):
            bouts = centre + np.array([[-1], [1]]) * length/2 * direction
            local = (bouts*.001-base.xpos) @ base.xmat.reshape(3,3)
            ET.SubElement(pied, "geom", name=f"precable_{nom}_{index}", type="cylinder",
                          fromto=" ".join(map(str,local.ravel())), size=str(diameter*.0005),
                          group="2", contype="0", conaffinity="0", mass="0")
    robot.write(dossier/"robot.xml",encoding="utf-8")
    include.set("file","robot.xml")
    scene.write(dossier/"scene.xml",encoding="utf-8")
    return dossier/"scene.xml"


if __name__=="__main__":
    pose=json.loads((DOSSIER/"hypotheses.json").read_text("utf8"))["46"]
    bilan={}; trajectoire=[]; repos=[]
    dossier=ICI.parent/"build"/"cycle-porte-fusible-46"
    dossier.mkdir(parents=True,exist_ok=True)
    scene=construire_scene(dossier,pose)
    modele,_,_=verifier(trajectoire,True,str(scene),bilan,repos,pose_video=True)
    assert all(modele.geom("precable_"+nom+"_0").id>=0 for nom in ("F1","F2"))
    np.savez_compressed(DOSSIER/"cycle-46.npz",
                        descente=trajectoire[bilan["debut_descente"]:bilan["debut_reveil"]],
                        levee=trajectoire[bilan["debut_reveil"]:])
    (DOSSIER/"dodo-reveil-46.json").write_text(json.dumps(bilan,indent=2,ensure_ascii=False)+"\n","utf8")
