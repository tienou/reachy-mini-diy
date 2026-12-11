"""Construire une scène d'étude AliExpress K raccourcie et rejouer le cycle dynamique."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from essai_bague import BUILD, ROOT, SCENE, Etude, bague_seule, degager, solide, surface

GAIN = 1.25
DECALAGE = np.array([1.219,-.638,-.378])
ANGLES = [.691,-.468,-1.805]
DEST = BUILD / "variante-1.25"


def ecrire_stl(path,v,f):
    triangles = v[f]
    data = np.zeros(len(f),dtype=[("n","<f4",3),("p","<f4",(3,3)),("attr","<u2")])
    data["p"]=triangles
    normales=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    data["n"]=normales/np.maximum(np.linalg.norm(normales,axis=1)[:,None],1e-20)
    path.write_bytes(bytes(80)+len(f).to_bytes(4,"little")+data.tobytes())


def creer():
    DEST.mkdir(parents=True,exist_ok=True)
    e=Etude()
    modele=ET.parse(SCENE)
    robot=ET.parse(SCENE.parent/modele.find("include").get("file"))
    for ref in robot.findall("./asset/*[@file]"):
        ref.set("file",str((SCENE.parent/ref.get("file")).resolve()))
    torse=robot.find(".//body[@name='body_down_3dprint']")
    def vec(x):
        return " ".join(f"{i:.12g}" for i in x)
    def lirepos(el):
        return np.fromstring(el.get("pos","0 0 0"),sep=" ")
    delta=np.array([0.,0.,GAIN])
    torse.set("pos",vec(lirepos(torse)-delta/1000))
    fixes=["pi-axial","Pi-vis","Pi-support","fil_option_dht22","DHT22","couvercle_DHT",
           "palonnier_rotation","support_rotation_essai","coupure-servos-2815","couvercle_etage"]
    for n in fixes:
        g=torse.find(f"geom[@name='{n}']")
        g.set("pos",vec(lirepos(g)+e.r0.T@delta/1000))

    v,_=e.fixe("servo2040_cablee")
    pivot=(v.max(0)+v.min(0))/2
    r=Rotation.from_euler("xyz",ANGLES,degrees=True).as_matrix()
    local=e.r0.T@r@e.r0
    for n in ["servo2040_cablee","Servo-vis","Servo-support"]:
        g=torse.find(f"geom[@name='{n}']")
        t=(e.r0.T@((np.eye(3)-r)@(pivot-e.t0)+DECALAGE+delta))/1000
        g.set("pos",vec(local@lirepos(g)+t))
        q0=np.fromstring(g.get("quat","1 0 0 0"),sep=" ")
        q=(Rotation.from_matrix(local)*Rotation.from_quat(np.roll(q0,-1))).as_quat()
        g.set("quat",vec(np.roll(q,1)))
    bague=bague_seule()
    prototype=degager(bague)
    assert len(prototype.decompose())==1
    v,f=surface(prototype)
    origine=np.r_[(v.max(0)[:2]+v.min(0)[:2])/2,v[:,2].min()]
    ecrire_stl(DEST/"bague-inferieure-essai.stl",v-origine,f)
    v,f=surface(degager(solide(*e.fixe("makermind"))+bague))
    fichier=DEST/"gabarit-hp-deux-degagements.stl"
    ecrire_stl(fichier,(v-e.t0)@e.r0,f)
    robot.find("./asset/mesh[@name='geo-makermind']").set("file",str(fichier))
    robot.write(DEST/"robot.xml",encoding="utf-8")
    modele.find("include").set("file","robot.xml")
    scene=DEST/"scene.xml"
    modele.write(scene,encoding="utf-8")
    return scene


if __name__=="__main__":
    scene=creer()
    sys.path.insert(0,str(next((ROOT/"pollen-diy/etudes").rglob("controle_montage_pollen.py")).parent))
    from controle_montage_pollen import tester
    tester(DEST,scene_preparee=(scene,[]))
