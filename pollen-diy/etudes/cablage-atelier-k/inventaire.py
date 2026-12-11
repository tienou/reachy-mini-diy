"""Repérer les extrémités du câblage affiché dans le repère du prototype K, au zéro MuJoCo."""
import csv
import sys
from pathlib import Path

import mujoco as mj
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "simulation"), str(ROOT / "pollen-diy")]
from passages_cables import Cablage
from verifier import geometrie, monde

NOMS = {
    "PD":"cartouche-usbc-pd", "F1":"porte-fusible-lame-reserve", "F1 sortie":"porte-fusible-lame-reserve",
    "Q1":"coupure-generale-2814", "Henge entrée":"henge_connectique", "Henge":"henge_connectique",
    "F2":"porte-fusible-servos-reserve", "F2 sortie":"porte-fusible-servos-reserve", "Q2":"coupure-servos-2815",
    "bascule":"bascule-volume-reserve", "LED":"voyant-3mm-reserve", "jack":"jack-audio-volume-reserve",
    "lacet":"mg90s_yaw", "DHT22":"DHT22", "LTR303":"LTR-303", "radar":"prise_radar",
    "caméra":"ov4689_camera", "Flex":"flex_xiao", "Flex SPK":"flex_xiao", "GY521":"prise_gy521",
    "NFC":"lecteur_pn532", "antenne G":"mg90s_antenna_left", "antenne D":"mg90s_antenna_right",
}
NOMS.update({n:"pi-axial" for n in ("GPIO","Pi audio","Pi 5 V","Pi USB","Pi USB caméra")})
NOMS.update({n:"servo2040_cablee" for n in ("bornier","USB Servo",*(f"JR {i}" for i in range(1,18,2)))})
NOMS.update({f"S{i}":f"mg90s_stewart_{i}" for i in range(1,7)})


def inventaire():
    import fcl
    model = mj.MjModel.from_xml_path(str(ROOT / "pollen-diy/scene-chapes-k.xml"))
    d = mj.MjData(model)
    mj.mj_kinematics(model,d)
    wires = Cablage(model,d)
    meshes = {}
    for nom in set(NOMS.values()):
        idx = model.geom(nom).id
        sommets, faces = geometrie(model,idx)
        sommets = monde(d,idx,sommets)
        bvh = fcl.BVHModel()
        bvh.beginModel(len(faces),len(sommets))
        bvh.addSubModel(np.ascontiguousarray(sommets),np.ascontiguousarray(faces,dtype=np.int32))
        bvh.endModel()
        meshes[nom] = fcl.CollisionObject(bvh)
    with np.load(ROOT/"pollen-diy/pieces/atelier-k/mouvements.npz") as archive:
        # Lors du dodo, ramener les extrémités de la courbe au zéro des corps porteurs.
        q = archive["descente"][-1]
        ligne = archive["cable_descente"][-1]
    repos = mj.MjData(model)
    repos.qpos[:] = q
    mj.mj_kinematics(model,repos)
    def zero(p,body):
        a,b = repos.body(body),d.body(body)
        return 1000*((p-a.xpos)@a.xmat.reshape(3,3)@b.xmat.reshape(3,3).T+b.xpos)
    cibles = {"reprise cou":[zero(ligne[0],"body_down_3dprint")],
              "jonction tête":[zero(ligne[-1],"xl_330")]}
    angle = np.deg2rad(42.5)
    rotation = np.array([[np.cos(angle),-np.sin(angle)], [np.sin(angle),np.cos(angle)]])
    cibles["HP"] = [np.r_[rotation@[39,y]+[-8.88156,1.073433],114.25711] for y in (-4.2,4.2)]
    def ecart(nom,p):
        if nom in cibles:
            return min(np.linalg.norm(p-v) for v in cibles[nom]), "repère du faisceau" if nom!="HP" else "sortie de fil modélisée la plus proche"
        point=fcl.CollisionObject(fcl.Sphere(.001),fcl.Transform(p))
        dist=fcl.distance(point,meshes[NOMS[nom]],fcl.DistanceRequest(),fcl.DistanceResult())
        return max(0,dist+.001),"surface du gabarit "+NOMS[nom]
    with (HERE/"extremites.csv").open("w",encoding="utf-8-sig",newline="") as out:
        writer=csv.writer(out,delimiter=";")
        writer.writerow(["ligne","côté","liaison","référence","écart mm","x mm","y mm","z mm"])
        for ident,passage in wires.passages.items():
            bornes = passage.courbe(d)[[0,-1]]*1000
            for cote,p in zip(("de","vers"),bornes):
                nom=wires.catalogue[ident][cote]
                distance,type_ref=ecart(nom,p)
                writer.writerow([ident,cote,nom,type_ref,round(distance,2),*p.round(2)])
if __name__=="__main__":
    inventaire()
