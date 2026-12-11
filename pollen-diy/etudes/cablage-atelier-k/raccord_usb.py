"""Chercher le virage USB en amont du bras S4 et rejoindre le trajet vers le Pi."""
import json
import numpy as np
from controle_connecteurs import enveloppe
from routage_connecteurs import HERE, ROOT, DEST, POSES
from essai_bague import Etude, bvh, ecart


def ajuster():
    e=Etude(ROOT/"pollen-diy/scene-compact-k.xml")
    trace=json.loads(DEST.read_bytes())
    original=np.array(json.loads((HERE/"controle-jupe-cordons-125.json").read_bytes())["entrees"]["lignes_monde"]["USB"])
    suite=np.array(trace["USB"])
    fixes={n:bvh(*e.fixe(n)) for n in ("fil_option_dht22","jupe_K_125","servo2040_cablee","makermind","bague_HP_K",*(f"cordon_JR{i}" for i in range(1,18,2)))}
    with np.load(POSES) as seq:
        tr=e.trace(np.concatenate([q[np.linspace(0,len(q)-1,12,dtype=int)] for q in seq.values()]))
    meilleur=None
    for i in (38,44,32,48):
        for j in (9,12,16):
            p,q=original[i],suite[j]
            a=p+10*(p-original[i-2])
            b=q-2*(suite[j+1]-q)
            for dz in (0,-3,3):
                for dy in (0,-4,4):
                    c=(p+q)/2+[0,dy,dz]
                    u=np.linspace(0,1,39)[:,None]
                    arc=(1-u)**4*p+4*u*(1-u)**3*a+6*u**2*(1-u)**2*c+4*u**3*(1-u)*b+u**4*q
                    g=enveloppe(arc,2.7)
                    fixe=min(ecart(bvh(*g),bb) for bb in fixes.values())
                    if fixe<1.0:continue
                    mobile,_=e.minimum(tr,g)
                    note=min(fixe,3.8,mobile)
                    if meilleur is None or note>meilleur[0]:
                        meilleur=note,fixe,mobile,np.vstack([original[:i],arc,suite[j+1:]])
    if meilleur is None:
        raise ValueError("Aucun raccord USB libre sur les variantes essayées")
    print("raccord USB",meilleur[:3])
    trace["USB"]=meilleur[-1].round(5).tolist()
    DEST.write_text(json.dumps(trace,separators=(",",":"))+"\n",encoding="utf-8")


if __name__=="__main__":
    ajuster()
