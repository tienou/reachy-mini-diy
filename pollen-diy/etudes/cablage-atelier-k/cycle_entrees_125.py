"""Cycle natif sur la jupe et les dix tronçons de câble assemblés, puis contrôle de la gaine Ø9."""
import json
import sys
import xml.etree.ElementTree as ET
import numpy as np
from essai_bague import ROOT, Etude, surface
from scene_bague import ecrire_stl
from jupe_125 import SORTIE
from cordons_125 import BASE, sorties_fiches, cordon
from controle_entrees_125 import REGLAGES, carte_equipee

FINAL=SORTIE/"cordons"


def assembler():
    FINAL.mkdir(exist_ok=True)
    e=Etude(SORTIE/"scene.xml")
    dep=sorties_fiches(e)
    scene=ET.parse(SORTIE/"scene.xml")
    robot=ET.parse(SORTIE/"robot.xml")
    carte,_=carte_equipee(e,dep)
    formes={"carte_sans_anciennes_amorces":surface(carte.transform(np.c_[BASE.T,np.zeros(3)]))}
    for n,(a,r) in REGLAGES.items():
        formes[n]=cordon(n,*dep[n],a,r,32)[0]
    torse=robot.find(".//body[@name='body_down_3dprint']")
    for n,(v,f) in formes.items():
        p=FINAL/(n+".stl")
        ecrire_stl(p,(v-e.t0)@e.r0,f)
        ET.SubElement(robot.find("asset"),"mesh",name=n,file=str(p),scale=".001 .001 .001")
        if n=="carte_sans_anciennes_amorces":
            g=torse.find("geom[@name='servo2040_cablee']")
            g.set("pos","0 0 0")
            g.set("quat","1 0 0 0")
            g.set("mesh",n)
        else:
            ET.SubElement(torse,"geom",name="cordon_"+n,mesh=n,type="mesh",mass="0",group="1",contype="0",conaffinity="0")
    robot.write(FINAL/"robot.xml",encoding="utf-8")
    scene.find("include").set("file","robot.xml")
    scene.write(FINAL/"scene.xml",encoding="utf-8")


def cycle():
    sys.path.insert(0,str(next((ROOT/"pollen-diy/etudes").rglob("controle_montage_pollen.py")).parent))
    from controle_montage_pollen import tester
    from faisceau_chapes_k import SurfacesChapes, mesurer, mj, Surface
    tester(FINAL,scene_preparee=(FINAL/"scene.xml",[]))
    m=mj.MjModel.from_xml_path(str(FINAL/"scene.xml"));d=mj.MjData(m);mj.mj_forward(m,d)
    guides=np.array([[46.15,35.94,106.65],[45.15,42.14,113.35],[44.40,49.37,121.89]])
    guides+=d.body("body_down_3dprint").xpos*1000-np.array([-.000245997,0,34.8])
    az,el=np.deg2rad([140.,-16.])
    direction=[np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)]
    c=SurfacesChapes(m)
    for n in REGLAGES:
        nom="cordon_"+n
        i=m.geom(nom).id
        c.pieces.append((nom,i,Surface(m,i)))
        c.bornes[nom]=np.inf
    with np.load(FINAL/"poses.npz") as archive:
        poses=np.concatenate([archive[p] for p in archive])
    bilan=mesurer(m,poses,libre=167.,cartes=True,surfaces=c,reprise_corps=guides,
                  direction_boucle=direction,points_boucle=[.352,.801,.791])
    bilan["borne_cordons_mm"]={n:min(10.,c.bornes["cordon_"+n]) for n in REGLAGES}
    (FINAL/"faisceau.json").write_text(json.dumps(bilan,indent=2),encoding="utf-8")
    print(len(poses),min(c.bornes.items(),key=lambda x:x[1]),flush=True)
if __name__=="__main__":
    assembler()
    cycle()
