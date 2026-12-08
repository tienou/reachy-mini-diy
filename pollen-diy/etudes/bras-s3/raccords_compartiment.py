"""Rechercher les raccords Henge vers Q1 et F2 dans l'implantation retenue."""
import heapq
import itertools
import json
import numpy as np
from scipy import ndimage
from scipy.interpolate import splprep, splev
from scipy.spatial.transform import Rotation

import compartiment_bas as bas
from compartiment_bas import OUT,PI,HENGE,SUPPORTS,COQUE,geom,fixe

PAS=1.5
ORIG=np.array([-81.,-81.,26.])
DIM=(109,109,48)


def ajouter(mask,points):
    q=np.rint((points-ORIG)/PAS).astype(int)
    q=q[((q>=0)&(q<mask.shape)).all(1)]
    mask[tuple(q.T)]=1


def nuage(s,interieur=True):
    f=bas.etude.ref.base.precedent
    p=f.nuage(s,1.1)
    return np.vstack([p,f.interieur(s)]) if interieur else p


def chercher(champ,a,b,rayon):
    def voxel(p): return tuple(np.rint((p-ORIG)/PAS).astype(int))
    debut,fin=voxel(a),voxel(b)
    voisins=[(np.array(v),np.linalg.norm(v)*PAS) for v in itertools.product((-1,0,1),repeat=3) if any(v)]
    seuil=rayon+3.45
    file=[(0.,0.,debut)]; prev={};cout={debut:0.}
    while file:
        _,d,i=heapq.heappop(file)
        if d>cout[i]: continue
        if i==fin: break
        pos=np.asarray(i)
        for delta,ds in voisins:
            p=pos+delta
            if np.any(p<0) or np.any(p>=DIM): continue
            k=tuple(p)
            if champ[k]<seuil and k!=fin: continue
            prix=d+ds*(1+.6/max(.3,champ[k]-seuil+1))
            if prix>=cout.get(k,np.inf): continue
            cout[k]=prix;prev[k]=i
            heapq.heappush(file,(prix+PAS*np.linalg.norm(p-fin),prix,k))
    if fin not in prev: raise ValueError(f"Accès fermé {champ[debut]:.1f} / {champ[fin]:.1f} mm")
    seq=[fin]
    while seq[-1]!=debut: seq.append(prev[seq[-1]])
    pts=np.vstack([a,ORIG+PAS*np.array(seq[::-1])[1:-1],b])
    return pts


def main():
    choix=json.loads((OUT/"implantation.json").read_bytes());h=choix["h"]
    dx,dy,angle=choix["pose"]
    rot=Rotation.from_euler("z",angle,degrees=True).as_matrix()
    c=bas.charger(bas.SOURCE)
    eq,routes=bas.implantation(c,h,choix["pose"])
    mask=np.zeros(DIM,bool)
    for n,o in eq.items(): ajouter(mask,nuage(o))
    for n,(r,p) in routes.items():
        if n not in ("Q1_entree_Henge","Henge_F2"):
            ajouter(mask,nuage(bas.enveloppe(p,r)))
    for g in c.geoms:
        n=c.names[g]
        if n in (*PI,*HENGE,*SUPPORTS,COQUE): continue
        fixe_pied=c.m.geom_bodyid[g]==c.m.body("body_foot_3dprint").id
        dz=0 if fixe_pied else h
        pts=None
        for rs,ts in c.phases.values():
            rs=rs[:,g];ts=ts[:,g]
            mobile=np.ptp(ts,0).max()>.02 or np.ptp(rs,0).max()>.001
            for i in np.linspace(0,len(ts)-1,37,dtype=int) if mobile else [0]:
                if pts is None: pts=nuage(c.shapes[g],"3dprint" not in n)
                ajouter(mask,pts@rs[i].T+ts[i]+[0,0,dz])
            if not mobile: break
    for n in ("Q1_entree_Henge","Henge_F2"):
        r,p=routes[n]
        point=p[0]
        direction=(np.array([1.,0,0]) if n.startswith("Q1") else np.array([-1.,0,0]))@rot.T
        depart=point+direction*11.
        if n.startswith("Q1"):
            cable=next(x for x in json.loads((bas.etude.ref.base.mono.CAO/"passages-branches.json").read_bytes()) if x["de"]=="Q1")
            queue=np.array([cable["sorties_prises_mm"][0],*cable["points_mm"][:16]])+[0,0,h]
            arrivee=queue[-1]
        else:
            d=json.loads((bas.etude.ref.base.mono.CAO/"etudes/quarkzman/passages-46.json").read_bytes())["Henge"]
            queue=np.array(d["trajet_mm"])
            arrivee=queue[-1]
        champ=PAS*ndimage.distance_transform_edt(~mask)
        xyz=np.moveaxis(np.indices(DIM),0,-1)*PAS+ORIG
        champ=np.minimum(champ,72.8-np.linalg.norm(xyz[:,:,:,:2],axis=3))
        # Rester dans la chambre, sauf au franchissement de la paroi près du raccord.
        fond=xyz[...,2]-bas.FOND-bas.PAROI
        toit=bas.Z+h-bas.PAROI-xyz[...,2]
        distance=np.linalg.norm(xyz[...,:2]-arrivee[:2],axis=3)
        for largeur in (12,30,60,155):
            loin=distance>largeur
            if n=="Henge_F2":
                libre=np.minimum(np.minimum(champ,np.where(loin,fond,np.inf)),toit)
            else:
                libre=np.minimum(np.minimum(champ,fond),np.where(loin,toit,np.inf))
            try: p=chercher(libre,depart,arrivee,r)
            except ValueError: continue
            # Conserver les directions de départ et de reprise du faisceau.
            debut=np.vstack([point,point+direction*6,p])
            tck,_=splprep(debut.T,s=2.0,k=3)
            pts=np.array(splev(np.linspace(0,1,1+int(np.linalg.norm(np.diff(debut,axis=0),axis=1).sum()/1.1)),tck)).T
            pts[0]=point;pts[-1]=arrivee
            bas.json_out("raccord-"+n+".json",dict(rayon=r,points=pts.tolist(),queue=queue[::-1].tolist(),
                         rayon_queue=r if n.startswith("Q1") else 1.55,pose=choix["pose"],h=h,
                         region_franchissement_mm=largeur))
            ajouter(mask,nuage(bas.enveloppe(pts,r)))
            print(n,len(pts),flush=True)
            break
        else:
            raise RuntimeError(f"Aucun passage pour {n}")


def reception():
    spec=json.loads((OUT/"implantation.json").read_bytes());h=spec["h"]
    c=bas.charger(OUT/f"modele-{h:g}")
    rapport={}
    for n in ("Q1_entree_Henge","Henge_F2"):
        d=json.loads((OUT/("raccord-"+n+".json")).read_bytes())
        p=np.array(d["points"]);q=np.array(d["queue"])
        formes={"principal":bas.enveloppe(p,d["rayon"]),"reprise":bas.enveloppe(q,d["rayon_queue"])}
        for cle,o in formes.items():
            exclus={COQUE,*SUPPORTS,n,"henge","henge_connectique","corps_etage"}
            if n.startswith("Q1") and cle=="reprise": exclus.add("coupure-generale-2814")
            if n=="Henge_F2" and cle=="reprise": exclus.add("porte-fusible-servos-reserve")
            obs=[g for g in c.geoms if c.names[g] not in exclus and "etage_corps_etage" not in c.names[g]]
            mesure=c.measure(o,obs,3.10)
            rapport[n+" "+cle]=mesure
            print(n,cle,{k:{n:v["min_borne_mm"] for n,v in s.items()} for k,s in mesure.items()},flush=True)
    bas.json_out("raccords-controle.json",rapport)


if __name__=="__main__":
    import sys
    if "controle" not in sys.argv: main()
    reception()
