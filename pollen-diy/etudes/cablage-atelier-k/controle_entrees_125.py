"""Rejouer les dix entrées, la jupe et ses supports sur chaque pose AliExpress K."""
import json
import numpy as np
from itertools import combinations
from manifold3d import Manifold as M
from cordons_125 import BASE, Etude, SORTIE, NOMS, sorties_fiches, cordon, obstacles
from essai_bague import bvh, ecart, solide, surface

REGLAGES={n:(0,5) for n in NOMS[:7]}
REGLAGES.update(JR15=(180,13),JR17=(180,8),USB=(235,14))


def bloc(lo,hi):
    return M.cube(np.subtract(hi,lo)).translate(lo)


def carte_equipee(e,dep):
    v,f=e.fixe("servo2040_cablee")
    carte=solide(v,f).transform(np.c_[BASE,np.zeros(3)])
    # Ôter les anciennes réservations de fils à partir des faces des fiches.
    # Les neuf boîtiers noirs et le manchon de la Goobay restent dans la carte.
    for n,(p,t) in dep.items():
        x,y,z=p@BASE.T
        if n=="USB":
            carte-=bloc([x-3,y-12.1,z-3],[x+3,y,z+3])
        else:
            carte-=bloc([x-1.52,10,z],[x+1.52,28,108])
    # Pour chaque entrée, exclure uniquement sa propre fiche emboîtée.
    autres={}
    for n,(p,t) in dep.items():
        x,y,z=p@BASE.T
        if n=="USB":
            fiche=bloc([x-6,y-.01,z-6],[x+6,y+25,z+6])
        else:
            fiche=bloc([x-1.36,y-4.11,81],[x+1.36,y+4.11,z+.01])
        sh=(carte-fiche).transform(np.c_[BASE.T,np.zeros(3)])
        autres[n]=bvh(*surface(sh))
    return carte,autres


def verifier():
    e=Etude(SORTIE/"scene.xml")
    dep=sorties_fiches(e)
    formes={};points={};fixes=obstacles(e)
    _,cartes=carte_equipee(e,dep)
    for n,(a,r) in REGLAGES.items():
        formes[n],p=cordon(n,*dep[n],a,r,32)
        points[n]=p.tolist()
    bv={n:bvh(*g) for n,g in formes.items()}
    avec_fixes={n:min((ecart(v,g),k) for k,g in fixes.items()) for n,v in bv.items()}
    avec_carte={n:ecart(v,cartes[n]) for n,v in bv.items()}
    # Sensibilité à l'épaisseur réelle de la gaine. Ces formes sont incluses
    # dans le gabarit nominal de 2 mm déjà éprouvé pour les autres obstacles.
    fins={}
    for ep in (1.3,1.4,1.5):
        jj={}
        for n in NOMS[:-1]:
            a,r=REGLAGES[n]
            forme,_=cordon(n,*dep[n],a,r,32,epaisseur_jr=ep)
            jj[n]=ecart(bvh(*forme),cartes[n])
        fins[str(ep)]=min(jj.values())
    voisins={a+" / "+b:ecart(bv[a],bv[b]) for a,b in combinations(bv,2)}
    res={"unites":"mm","rayons_et_directions":{n:{"angle_deg":a,"rayon_axe_mm":r} for n,(a,r) in REGLAGES.items()},
         "sections_mm":{"JR":[2,7.2],"USB_diametre":5.35},"longueur_calculee_apres_fiche_mm":32,
         "lignes_monde":points,"avec_fixes":avec_fixes,"avec_carte_hors_fiche_propre":avec_carte,
         "entre_cordons":voisins,"essai_epaisseur_JR_vers_fiche_voisine_mm":fins,"phases":{}}
    # Les supports et la paroi sont contrôlés séparément. La jupe est leur union.
    for n in ("HP-support","Pi-support","Servo-support","couvercle_etage"):
        formes[n]=e.fixe(n)
    # Consigner séparément les pièces mobiles et les six carters fixés au corps.
    moving=[j for j,n in enumerate(e.mobiles) if not n.startswith("mg90s_stewart_")]
    fixed_housings={}
    for n in ("HP-support","Pi-support","Servo-support","couvercle_etage"):
        g=bvh(*formes[n])
        fixed_housings[n]=min((ecart(g,bvh(*e.fixe("mg90s_stewart_"+str(i)))),i) for i in range(1,7))
    res["structures_vers_carters_fixes"]=fixed_housings
    import copy
    mec=copy.copy(e)
    mec.mobiles=[e.mobiles[j] for j in moving]
    mec.objets=[e.objets[j] for j in moving]
    with np.load(SORTIE/"poses.npz") as archive:
        for ph,qs in archive.items():
            trace=e.trace(qs)
            res["phases"][ph]={"poses":len(qs),"jeux":{n:e.minimum(trace,g) for n,g in formes.items()}}
            tr=trace[0][:,moving],trace[1][:,moving]
            res["phases"][ph]["jupe_vers_mobile"]=mec.minimum(tr,formes["couvercle_etage"])
    (SORTIE/"entrees.json").write_text(json.dumps(res,indent=2),encoding="utf-8")
    print("fixes",avec_fixes,"carte",avec_carte,"cordons",min(voisins.items(),key=lambda x:x[1]),flush=True)
    for n in formes:
        print(n,min((r['jeux'][n][0],ph,str(r['jeux'][n][1])) for ph,r in res['phases'].items()),flush=True)
if __name__=="__main__":
    verifier()
