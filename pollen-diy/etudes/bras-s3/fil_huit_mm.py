"""Passage GPIO–DHT22 de la variante +8 mm, dans le repère monde au neutre."""
import json
import os
import shutil
import sys
import xml.etree.ElementTree as ET
from itertools import product
from pathlib import Path

import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import ConvexHull

from encoche import cordon
from implantation_huit_mm import OUT, bas, fils, matrice, recherche

DOS = OUT / "maillages"
ETUDE = Path(__file__).parent / "lot-six" / "petite-rehausse"
ORIG = np.array([-80., -80., 12.])
DIM = (161,161,151)
RAYON = 1.2
FIL = "fil_option_dht22"


def bornes(dossier=DOS,hausse=8):
    choix=json.loads((dossier/"choix.json").read_bytes())
    pi=next(n for n in choix if n.startswith("pi-"))
    m=matrice(choix[pi])
    ancien=json.loads((bas.etude.ref.base.mono.CAO.parent/"impression-mm/passage-dht22/fil-dht22.json").read_bytes())
    # Même position le long de la barrette que le départ GPIO de l'étude.
    # Le fil libre commence sur la face de raccordement du connecteur.
    ref=bas.charger(bas.SOURCE)
    header=bas.normaliser(ref,("pi4_gpio",),"pi4_ports",np.zeros(3))["pi4_gpio"]
    origine=m[:,:3]@[-43,27,header.bounding_box()[5]]+m[:,3]
    return pi,origine,np.array(ancien["points_avec_extremites_mm"][-1])+[0,0,hausse]


def marquer(mask,pts):
    ix=np.rint(pts-ORIG).astype(int)
    ix=ix[((ix>=0)&(ix<DIM)).all(1)]
    mask[tuple(ix.T)]=1


def calculer_champ(dossier=DOS,hausse=8):
    c=bas.charger(dossier)
    pi,debut,fin=bornes(dossier,hausse)
    occ=np.zeros(DIM,bool)
    xy=np.indices(DIM[:2]).reshape(2,-1).T+ORIG[:2]
    coques=[bas.fixe(c,n) for n in (bas.COQUE,bas.etude.ref.COQUE,"body_foot_3dprint/body_foot_3dprint")]
    for k in range(DIM[2]):
        polys=[p for u in coques for p in u.slice(k+ORIG[2]).to_polygons()]
        if not polys:
            occ[:,:,k]=True
            continue
        h=ConvexHull(np.vstack(polys)).equations
        occ[:,:,k]=((xy@h[:,:2].T+h[:,2]).max(1)>-1).reshape(DIM[:2])
    spec={pi:np.zeros_like(occ),"DHT22":np.zeros_like(occ)}
    for g in c.geoms:
        n=c.names[g]
        if n==FIL:continue
        dest=spec.get(n,occ)
        obj=c.shapes[g]
        pts=recherche.nuage(obj)
        for rs,ts in c.phases.values():
            rs,ts=rs[:,g],ts[:,g]
            mobile=np.ptp(ts,axis=0).max()>.01 or np.ptp(rs,axis=0).max()>.0002
            indices=np.linspace(0,len(ts)-1,min(len(ts),49),dtype=int) if mobile else [0]
            for i in indices:
                marquer(dest,pts@rs[i].T+ts[i])
            if not mobile:break
    champs={}
    for n,mask in [("commun",occ),*spec.items()]:
        mask |= ndimage.binary_closing(mask,iterations=1)
        champs[n]=ndimage.distance_transform_edt(~mask).astype("float32")
    np.savez(dossier/"champs-fil.npz",**champs)


def passage(dossier=DOS,hausse=8):
    pi,debut,fin=bornes(dossier,hausse)
    with np.load(dossier/"champs-fil.npz") as f:
        commun=f["commun"]
        champ=np.minimum.reduce([commun,f[pi],f["DHT22"]])
    def valeurs(pts):
        return ndimage.map_coordinates(champ,(pts-ORIG).T,order=1,prefilter=False,cval=0.)
    def segment(a,b):
        return np.linspace(a,b,max(2,int(np.ceil(np.linalg.norm(b-a)*3))+1))
    choix=json.loads((dossier/"choix.json").read_bytes())
    rot=matrice(choix[pi])[:,:3]
    anciens=np.array(json.loads((bas.etude.ref.base.mono.CAO.parent/"impression-mm/passage-dht22/fil-dht22.json").read_bytes())["points_avec_extremites_mm"])
    entree=anciens[-4]+[0,0,hausse]
    sorties=[]
    for angle in np.linspace(0,2*np.pi,64,endpoint=False):
        for hauteur in np.linspace(0,1.4,11):
            u=np.array([np.cos(angle),np.sin(angle),hauteur])
            if u[1]<-.1:continue
            u=rot@u/np.linalg.norm(u)
            for longueur in (12.,16.,20.):
                bout=debut+u*longueur
                ligne=segment(debut,bout)
                marge=ndimage.map_coordinates(commun,(ligne-ORIG).T,order=1,prefilter=False).min()
                libre=ligne[np.linalg.norm(ligne-debut,axis=1)>=7.]
                marge=min(marge,valeurs(libre).min())
                sorties.append((marge,bout))
    for seuil in (5.8,5.25,4.9,4.55,4.2,3.8):
        libre=champ>=seuil
        composantes,_=ndimage.label(libre,structure=np.ones((3,3,3)))
        def case(pt):return tuple(np.rint(pt-ORIG).astype(int))
        ident=composantes[case(entree)]
        if not ident:continue
        possibles=[(m,b) for m,b in sorties if m>=2.8 and composantes[case(b)]==ident]
        if not possibles:continue
        marge,sortie=max(possibles,key=lambda e:e[0]-.008*np.linalg.norm(e[1]-entree))
        libre=composantes==ident
        cellules=np.array(np.where(libre)).T
        index=np.full(DIM,-1,np.int32)
        index[tuple(cellules.T)]=np.arange(len(cellules))
        ia,ib=(index[case(b)] for b in (sortie,entree))
        sources=[];dest=[];couts=[]
        for d in product((-1,0,1),repeat=3):
            if d<=(0,0,0):continue
            q=cellules+d
            ok=((q>=0)&(q<DIM)).all(1)
            i=np.flatnonzero(ok); q=q[i]
            j=index[tuple(q.T)]
            ok=j>=0
            i,j,q=i[ok],j[ok],q[ok]
            jeu=np.minimum(champ[tuple(cellules[i].T)],champ[tuple(q.T)])
            sources.append(i);dest.append(j)
            couts.append(np.linalg.norm(d)*(1+6/np.maximum(jeu-2,0.3)**2))
        graph=sparse.csr_matrix((np.concatenate(couts),(np.concatenate(sources),np.concatenate(dest))),
                                shape=(len(cellules),len(cellules)))
        distances,parents=dijkstra(graph,directed=False,indices=ia,return_predecessors=True)
        if not np.isfinite(distances[ib]):continue
        seq=[ib]
        while seq[-1]!=ia: seq.append(parents[seq[-1]])
        points=cellules[seq[::-1]]+ORIG
        points[0],points[-1]=sortie,entree
        simplifie=[points[0]]
        i=0
        while i<len(points)-1:
            j=i+1
            for k in range(len(points)-1,i+1,-1):
                line=segment(points[i],points[k])
                if valeurs(line).min()>=seuil-.20:
                    j=k;break
            simplifie.append(points[j]);i=j
        courbe=np.vstack([debut,simplifie,fin])
        for _ in range(3):
            a,b=courbe[:-1],courbe[1:]
            courbe=np.vstack([courbe[0],np.stack([.75*a+.25*b,.25*a+.75*b],axis=1).reshape(-1,3),courbe[-1]])
        plan=dict(de="GPIO",vers="DHT22",repere=f"Monde au neutre, rehausse totale +{hausse} mm",
                  rayon_enveloppe_mm=RAYON,pi=pi,points_avec_extremites_mm=courbe.tolist(),
                  longueur_mm=float(np.linalg.norm(np.diff(courbe,axis=0),axis=1).sum()),seuil_grille_mm=seuil)
        fils.enregistrer(dossier/"fil-propose.json",plan)
        print(seuil,plan["longueur_mm"],np.round(simplifie,1).tolist(),flush=True)
        return
    raise ValueError(f"Aucun chemin par la grille aux extrémités {valeurs(np.array([debut,fin]))}")


def troncon(pts,a,b):
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    d=np.r_[a,s[(s>a)&(s<b)],b]
    return np.column_stack([np.interp(d,s,p) for p in pts.T])


def affiner(dossier=DOS,hausse=8):
    plan=json.loads((dossier/"fil-propose.json").read_bytes())
    pts=np.array(plan["points_avec_extremites_mm"])
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    d=np.linspace(0,s[-1],1+int(np.ceil(s[-1]/.75)))
    pts=np.column_stack([np.interp(d,s,col) for col in pts.T])
    c=bas.charger(dossier)
    pi,debut,fin=bornes(dossier,hausse)
    boule=bas.M.sphere(RAYON*1.03,20)
    rs,ts=c.phases["repos"]
    objets=[]
    for g in c.geoms:
        if c.names[g]==FIL:continue
        forme=c.shapes[g].transform(np.c_[rs[0,g],ts[0,g]])
        bb=np.array(forme.bounding_box()).reshape(2,3)
        objets.append((c.names[g],forme,bb))
    for _ in range(32):
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
        deltas=np.zeros_like(pts)
        pire=6
        for n,forme,bb in objets:
            ids=np.flatnonzero(((pts>=bb[0]-5.5)&(pts<=bb[1]+5.5)).all(axis=1))
            for i in ids:
                # Les deux prises sont les seules pièces autorisées à toucher les terminaisons.
                if i in (0,len(pts)-1) or (n==pi and s[i]<5.9) or (n=="DHT22" and s[-1]-s[i]<6.9):continue
                p=pts[i]
                jeu=boule.translate(p).min_gap(forme,4.)
                pire=min(pire,jeu)
                if jeu>=3.55:continue
                gradient=np.array([boule.translate(p+a).min_gap(forme,5)-boule.translate(p-a).min_gap(forme,5)
                                   for a in .12*np.eye(3)])/.24
                deltas[i]+=(3.55-jeu)*gradient
        if pire>=3.46:break
        deltas=ndimage.gaussian_filter1d(deltas,2,axis=0)
        scale=np.clip(s/4,0,1)*np.clip((s[-1]-s)/4,0,1)
        pts+=.8*scale[:,None]*deltas
        pts[1:-1]+=.14*(pts[:-2]+pts[2:]-2*pts[1:-1])
    plan.update(points_avec_extremites_mm=pts.tolist(),longueur_mm=np.linalg.norm(np.diff(pts,axis=0),axis=1).sum())
    fils.enregistrer(dossier/"fil-propose.json",plan)


def controler(dossier,plan,cycle_entier,relire=False,extremites=None):
    c=bas.charger(dossier)
    pi,debut,fin=extremites if extremites is not None else bornes()
    pts=np.array(plan["points_avec_extremites_mm"])
    assert np.allclose(pts[[0,-1]],[debut,fin],atol=.001)
    total=np.linalg.norm(np.diff(pts,axis=0),axis=1).sum()
    tout=cordon(pts,RAYON)
    if relire:
        relu=bas.fixe(c,FIL)
        if not np.allclose(tout.bounding_box(),relu.bounding_box(),atol=.015):
            raise ValueError("Le maillage du fil a changé de repère")
        tout=relu
    libre_pi=cordon(troncon(pts,7,total),RAYON)
    libre_capteur=cordon(troncon(pts,0,total-7),RAYON)
    mesure={}
    for g in c.geoms:
        n=c.names[g]
        if n==FIL:continue
        if n=="xl_330/stewart_link_ball__2":
            n+=f"_geom_{g}"
        obj=libre_pi if n==pi else libre_capteur if n=="DHT22" else tout
        if not cycle_entier:
            rs,ts=c.phases["repos"]
            ecart=obj.min_gap(c.shapes[g].transform(np.c_[rs[0,g],ts[0,g]]),4.)
            if ecart<4.:mesure[n]=round(ecart,4)
        else:
            analyse=c.measure(obj,[g],6.05)
            for ph,obs in analyse.items():
                if obs:mesure.setdefault(ph,{})[n]=next(iter(obs.values()))
    h=bas.union(bas.fixe(c,n) for n in ("henge","henge_connectique"))
    mesure["henge_equipe_mm"]=tout.min_gap(h,160.)
    return mesure


def monter_fil(xml,dossier,plan,modele):
    pts=np.array(plan["points_avec_extremites_mm"])
    data=bas.mj.MjData(modele)
    bas.mj.mj_forward(modele,data)
    corps=data.body("body_down_3dprint")
    r=corps.xmat.reshape(3,3).T
    local=np.c_[r,-r@(1000*corps.xpos)]
    fichier=plan.get("fichier_stl","gpio-dht22-8mm.stl")
    bas.exporter(dossier/fichier,cordon(pts,plan["rayon_enveloppe_mm"]).transform(local))
    xml.find(f".//asset/mesh[@name='{FIL}']").set("file",fichier)


def rejouer():
    plan=json.loads((DOS/"fil-propose.json").read_bytes())
    dest=DOS/"faisceau"
    dest.mkdir(exist_ok=True)
    xml=ET.parse(DOS/"robot.xml")
    for asset in xml.findall("./asset/*[@file]"):
        asset.set("file",Path(os.path.relpath(DOS/asset.get("file"),dest)).as_posix())
    modele=bas.mj.MjModel.from_xml_path(str((DOS/"scene.xml").resolve()))
    monter_fil(xml,dest,plan,modele)
    xml.write(dest/"robot.xml",encoding="utf-8")
    shutil.copyfile(DOS/"scene.xml",dest/"scene.xml")
    poses,repos,bilan=[],[],{}
    bas.verifier(poses,True,str((dest/"scene.xml").resolve()),bilan,repos,pose_video=True)
    i,j=bilan["debut_descente"],bilan["debut_reveil"]
    np.savez(dest/"cycle-essai.npz",descente=poses[i:j],repos=repos,reveil=poses[j:])
    controle=controler(dest,plan,True,relire=True)
    r=dict(cycle=bilan,jeux=controle)
    fils.enregistrer(dest/"mesures-fil.json",r)
    for ph in ("descente","repos","reveil"):
        print(ph, sorted((v["min_borne_mm"],n) for n,v in controle[ph].items())[:7],flush=True)
    print("Henge",controle["henge_equipe_mm"],flush=True)


if __name__=="__main__":
    if sys.argv[1]=="champ":calculer_champ()
    if sys.argv[1]=="passage":passage()
    if sys.argv[1]=="affiner":affiner()
    if sys.argv[1]=="rejouer":rejouer()
    if sys.argv[1] in ("repos","balayage"):
        plan=json.loads((DOS/"fil-propose.json").read_bytes())
        resultat=controler(DOS,plan,sys.argv[1]=="balayage")
        print(resultat,flush=True)
        fils.enregistrer(DOS/("fil-"+sys.argv[1]+".json"),resultat)
