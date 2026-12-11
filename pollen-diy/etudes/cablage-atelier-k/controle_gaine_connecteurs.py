"""Contrôler la gaine commune avec les huit liaisons indépendantes et la mécanique."""
import json
import numpy as np
from essai_bague import ROOT,HERE,Etude,mj
from routage_connecteurs import POSES
from jeu_faisceau import Surface,ControlePassage
from faisceau import mesurer


def verifier():
    e=Etude(ROOT/"pollen-diy/scene-compact-k.xml")
    surf=object.__new__(ControlePassage)
    noms=set(e.mobiles)|{"jupe_K_125","bague_HP_K","pi-axial","servo2040_cablee","makermind"}
    noms.update("suite_"+n for n in ("USB","JR1","JR3","JR5","JR7","JR9","JR11","JR13"))
    surf.bornes={n:np.inf for n in noms}
    surf.pieces=[(n,e.m.geom(n).id,Surface(e.m,e.m.geom(n).id)) for n in noms]
    guides=np.array([[46.15,35.94,106.65],[45.15,42.14,113.35],[44.40,49.37,121.89]])
    guides+=e.t0-np.array([-.000245997,0.,34.8])
    az,el=np.deg2rad([140.,-16.])
    with np.load(POSES) as seq:
        qs=np.concatenate(list(seq.values()))
    resultat=mesurer(e.m,qs,libre=167.,cartes=True,surfaces=surf,reprise_corps=guides,
                     direction_boucle=[np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)],points_boucle=[.352,.801,.791])
    print("poses impossibles",resultat["poses_impossibles"],"minimum",min(surf.bornes.items(),key=lambda x:x[1]),flush=True)
    (HERE/"controle-gaine-avec-cordons.json").write_text(json.dumps(resultat,ensure_ascii=False,indent=2),encoding="utf-8")


if __name__=="__main__":
    verifier()
