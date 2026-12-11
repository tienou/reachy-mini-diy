"""Changer le virage des deux cordons d'antenne avant la périphérie des bielles."""
import json
import numpy as np
from controle_connecteurs import enveloppe
from routage_connecteurs import DEST,POSES,ROOT,HERE
from essai_bague import Etude,bvh,ecart


def regler():
    e=Etude(ROOT/"pollen-diy/scene-compact-k.xml")
    routes=json.loads(DEST.read_bytes())
    original=json.loads((HERE/"controle-jupe-cordons-125.json").read_bytes())["entrees"]["lignes_monde"]
    fixes=[bvh(*e.fixe(n)) for n in ("HP-vis","HP-clips","makermind","jupe_K_125","bague_HP_K","fil_option_dht22","servo2040_cablee","mg90s_stewart_1","mg90s_stewart_6")]
    obstacles=[bvh(*enveloppe(p,2.675,n)) for n,p in routes.items() if n not in ("JR15","JR17")]
    keep=[j for j,i in enumerate(e.ids) if e.m.geom_bodyid[i]!=e.torse.id]
    e.ids=[e.ids[j] for j in keep];e.objets=[e.objets[j] for j in keep];e.mobiles=[e.mobiles[j] for j in keep]
    with np.load(POSES) as seq:
        tr=e.trace(np.concatenate([q[np.linspace(0,len(q)-1,12,dtype=int)] for q in seq.values()]))
    u=np.linspace(0,1,29)[:,None]
    for n in ("JR17","JR15"):
        src=np.array(original[n]);q=np.array(routes[n])
        best=None
        for i in (38,32,44,26):
            for j in (7,10,14,18):
                p,end=src[i],q[j]
                for dx,dz in ((0,0),(-5,0),(-3,6),(0,-5),(-8,-3)):
                    c=p+8*(p-src[i-2])
                    d=end-2*(q[j+1]-end)+[dx,0,dz]
                    raccord=(1-u)**3*p+3*u*(1-u)**2*c+3*u*u*(1-u)*d+u**3*end
                    g=enveloppe(raccord,0,n);obj=bvh(*g)
                    fixe=min(ecart(obj,o) for o in fixes+obstacles)
                    if fixe<.22:
                        continue
                    motion=e.minimum(tr,g)[0]
                    if motion<3.20:
                        continue
                    score=min(motion-2.95,fixe)
                    if best is None or score>best[0]:
                        best=score,np.vstack([src[:i],raccord,q[j+1:]])
        if best is None:
            raise ValueError(n+" : aucun virage admissible")
        print(n,best[0],flush=True)
        routes[n]=best[1].round(5).tolist()
        obstacles.append(bvh(*enveloppe(best[1],0,n)))
    DEST.write_text(json.dumps(routes,separators=(",",":"))+"\n",encoding="utf-8")


if __name__=="__main__":
    regler()
