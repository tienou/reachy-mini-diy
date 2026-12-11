"""Rejouer le faisceau Ø9 sur la scène et les poses raccourcies."""
import json
import sys

import numpy as np

from scene_bague import DEST, ROOT
sys.path.insert(0,str(next((ROOT/"pollen-diy/etudes").rglob("faisceau_chapes_k.py")).parent))
from faisceau_chapes_k import SurfacesChapes, mesurer, mj

def controler():
    m=mj.MjModel.from_xml_path(str(DEST/"scene.xml"))
    d=mj.MjData(m)
    mj.mj_forward(m,d)
    orig=d.body("body_down_3dprint").xpos*1000
    guides=np.array([[46.15,35.94,106.65],[45.15,42.14,113.35],[44.40,49.37,121.89]])
    guides+=orig-np.array([-.000245997,0.,34.8])
    az,el=np.deg2rad([140.,-16.])
    direction=[np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)]
    surfaces=SurfacesChapes(m)
    with np.load(DEST/"poses.npz") as archive:
        poses=np.concatenate([archive[p] for p in archive])
    bilan=mesurer(m,poses,libre=167.,cartes=True,surfaces=surfaces,reprise_corps=guides,
                  direction_boucle=direction,points_boucle=[.352,.801,.791])
    (DEST/"faisceau.json").write_text(json.dumps(bilan,indent=2,ensure_ascii=False),encoding="utf-8")
    print(len(poses),bilan["poses_impossibles"],min(surfaces.bornes.items(),key=lambda x:x[1]),flush=True)
if __name__=="__main__":
    controler()
