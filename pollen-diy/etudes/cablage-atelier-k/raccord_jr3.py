"""Décroiser JR3 et JR17 près de l'étage du Pi avec les fiches branchées."""
import json
import numpy as np
from essai_bague import ROOT,Etude,bvh,ecart
from controle_connecteurs import enveloppe
from routage_connecteurs import DEST,POSES


def ajuster():
    e=Etude(ROOT/"pollen-diy/scene-compact-k.xml")
    a=json.loads(DEST.read_bytes())
    original=np.asarray(a["JR3"])
    voisin=bvh(*enveloppe(a["JR17"],0,"JR17"))
    autres=[bvh(*enveloppe(p,2.675,n)) for n,p in a.items() if n not in ("JR17","JR3")]
    fixes=[bvh(*e.fixe(n)) for n in ("pi-axial","mg90s_stewart_1","mg90s_stewart_2","servo2040_cablee","jupe_K_125","Pi-vis")]
    w=np.exp(-np.linalg.norm(original-[29.2,38.2,77.2],axis=1)**2/60)[:,None]
    best=None
    for deplacement in np.vstack((np.eye(3),-np.eye(3))):
        for valeur in (1.,2.,3.,4.):
            p=original+w*deplacement*valeur
            obj=bvh(*enveloppe(p,0,"JR3"))
            jeu=ecart(obj,voisin)
            if jeu<.18:
                continue
            reste=min(ecart(obj,v) for v in autres+fixes)
            note=min(jeu,reste)
            if best is None or note>best[0]:
                best=note,p
    if best is None:raise ValueError("Croisement à résoudre")
    print(best[0],flush=True)
    a["JR3"]=best[1].round(5).tolist()
    DEST.write_text(json.dumps(a,separators=(",",":"))+"\n",encoding="utf-8")


if __name__=="__main__":
    ajuster()
