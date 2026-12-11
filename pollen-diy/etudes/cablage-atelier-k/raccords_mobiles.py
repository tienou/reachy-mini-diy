"""Extrémités des deux antennes et du lacet dans leurs repères porteurs."""
import json
import numpy as np
from essai_bague import ROOT, HERE, mj
from routage_connecteurs import DEST

TETE="xl_330"
FICHIER=DEST.with_name("terminaisons-mobiles.json")


def ancrage_tete(e):
    with np.load(ROOT/"pollen-diy/pieces/atelier-k/mouvements-compact.npz") as seq:
        q,p=seq["descente"][0],seq["cable_descente"][0,-1]
    d=mj.MjData(e.m)
    d.qpos[:]=q
    mj.mj_kinematics(e.m,d)
    corps=d.body(TETE)
    local=(p-corps.xpos)@corps.xmat.reshape(3,3)
    b=e.d.body(TETE)
    return 1000*(b.xpos+local@b.xmat.reshape(3,3).T)


def raccords():
    out = {}
    for prise in ("JR15", "JR17"):
        with np.load(HERE/"supports-antennes-ouverts"/(prise+".npz")) as trace:
            out[prise] = trace["q"].tolist()
    # Cordon de lacet au pied. Le guide débute à x=8,65 mm, sur le flanc x=6,1.
    out["JR13"]=[[8.65,0,23.8],[6.1,0,23.8]]
    FICHIER.write_text(json.dumps(out,separators=(",",":"))+"\n",encoding="utf-8")


if __name__=="__main__":
    raccords()
