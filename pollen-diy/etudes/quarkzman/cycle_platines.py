"""Assembler la variante sur les repères CAO et contrôler le cycle avec les neuf MG90S."""
from pathlib import Path
import hashlib
import json
import xml.etree.ElementTree as ET
import numpy as np
from platines_46 import POSES, SORTIE, maquettes, berceau, enveloppe, bride_pd, ICI, exporter, mj
from verifier import verifier

# Noms de maillages MuJoCo d'origine et noms des STL imprimables correspondants.
COQUES = {"body_foot_3dprint":"body_foot_3dprint-equipe",
          "body_turning_3dprint":"body_turning_3dprint-equipe"}

def preparer():
    SORTIE.mkdir(parents=True,exist_ok=True)
    modele,data,objets=maquettes()
    objet={"bride-cartouche-pd":bride_pd()}
    objet.update({n:objets[n] for n in COQUES})
    for n in POSES:
        objet["platine-amovible-fusible-"+n]=berceau(n,objets)
        objet["porte-fusible-"+("lame-reserve" if n=="F1" else "servos-reserve")]=enveloppe(n)
    scene=ET.parse(ICI/"scene-fixations-options.xml")
    include=scene.find("include")
    robot=ET.parse(ICI/include.get("file"))
    ref=data.body("body_foot_3dprint")
    rot=ref.xmat.reshape(3,3).T
    for mesh in robot.findall("./asset/mesh[@file]"):
        n=mesh.get("name")
        if n in objet:
            path=SORTIE/(COQUES.get(n,n)+".stl")
            exporter(path,objet[n].transform(np.c_[rot,-1000*rot@ref.xpos]))
        else:
            path=(ICI/mesh.get("file")).resolve()
        mesh.set("file",str(path))
    robot.find("compiler").set("meshdir",".")
    robot.write(SORTIE/"robot.xml",encoding="utf-8")
    include.set("file","robot.xml")
    scene.write(SORTIE/"scene.xml",encoding="utf-8")
    return SORTIE/"scene.xml"

if __name__=="__main__":
    scene=preparer()
    poses=[];bilan={};repos=[]
    modele,_,_=verifier(poses,True,str(scene),bilan,repos,pose_video=True)
    debut=bilan["debut_descente"];fin=bilan["debut_reveil"]
    np.savez_compressed(SORTIE/"cycle.npz",descente=poses[debut:fin],levee=poses[fin:])
    (SORTIE/"dodo-reveil.json").write_text(json.dumps(bilan,indent=2,ensure_ascii=False)+"\n","utf8")

    noms=["bride-cartouche-pd","platine-amovible-fusible-F1","platine-amovible-fusible-F2","porte-fusible-lame-reserve","porte-fusible-servos-reserve"]
    empreintes={n:hashlib.sha256((SORTIE/(n+".stl")).read_bytes()).hexdigest() for n in [*noms,*COQUES.values()]}
    (SORTIE/"cycle-stl.json").write_text(json.dumps(empreintes,indent=2),"utf8")
