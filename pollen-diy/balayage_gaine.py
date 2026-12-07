"""Volumes occupés par la gaine Ø9 dans les repères du socle et de la tête."""
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree
from passage_branches import DIM, ORIGINE, PAS, ICI, mj

RESOLUTION=.4
PAS_GAINE=.5
# Somme des bornes d'échantillonnage le long de la courbe et d'arrondi spatial.
INCERTITUDE=PAS_GAINE/2+RESOLUTION*np.sqrt(3)/2


def nuages(modele):
    donnees=mj.MjData(modele);mj.mj_forward(modele,donnees)
    noms=("body_down_3dprint","xl_330")
    origines=[(donnees.body(n).xpos.copy()*1000,donnees.body(n).xmat.reshape(3,3).copy()) for n in noms]
    groupes={k:[] for k in ("corps","reprise","tete")}
    for fichier in ("cycle_pollen.npz","atelier/emotions/mouvements-pollen.npz"):
        with np.load(ICI.parent/"simulation"/fichier) as z:
            for geste in z:
                if geste.startswith("cable_"):continue
                cables=z["cable_"+geste]
                cache={k:[] for k in groupes}
                for q,f in zip(z[geste],cables,strict=True):
                    donnees.qpos[:]=q
                    mj.mj_kinematics(modele,donnees)
                    courbe=f*1000
                    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(courbe,axis=0),axis=1))]
                    # Inclure explicitement les deux limites de la reprise basse et de la bride.
                    s=np.unique(np.r_[np.arange(0,arc[-1],PAS_GAINE),12.,165.,arc[-1]])
                    interp=np.column_stack([np.interp(s,arc,col) for col in courbe.T])
                    for j,n in enumerate(noms):
                        origine,rot=origines[j];b=donnees.body(n)
                        pts=np.rint((((interp-b.xpos*1000)@b.xmat.reshape(3,3))@rot.T+origine)/RESOLUTION).astype(np.int32)
                        if j==0:
                            cache["corps"].append(pts)
                            cache["reprise"].append(pts[s>=12])
                        else:cache["tete"].append(pts[s<=165])
                for k in groupes:
                    groupes[k].append(np.unique(np.vstack(cache[k]),axis=0))
    return {k:np.unique(np.vstack(v),axis=0)*RESOLUTION for k,v in groupes.items()}


def groupe(t):
    if t["de"]=="jonction tête":return "tete"
    if t["vers"]=="reprise cou":return "reprise"
    return "corps"


def champs(nuage):
    resultat={}
    for k,points in nuage.items():
        libre=np.ones(DIM,bool)
        idx=np.rint((points-ORIGINE)/PAS).astype(int)
        idx=idx[((idx>=0)&(idx<DIM)).all(axis=1)]
        libre[tuple(idx.T)]=False
        resultat[k]=distance_transform_edt(libre)*PAS - (4.5+3.+INCERTITUDE+PAS*np.sqrt(3)/2)
    return resultat


def detourner(traces, champ_mobile, nuage):
    from passage_branches import SORTIES, chemin
    mesurer_jeux(traces,nuage)
    gaine=champs(nuage)
    for t in sorted(traces,key=lambda ligne:ligne["jeu_gaine_cycle_gestes_mm"]):
        if t["jeu_gaine_cycle_gestes_mm"]>=3.65:continue
        libre=np.full(DIM,1000.,dtype=np.float32)
        for autre in traces:
            if autre is t:continue
            occ=np.ones(DIM,bool)
            points=np.rint((np.asarray(autre["points_mm"])-ORIGINE)/PAS).astype(int)
            occ[tuple(points.T)]=False
            marge=distance_transform_edt(occ)*PAS-autre["rayon_enveloppe_mm"]
            for nom in {t["de"],t["vers"]}&{autre["de"],autre["vers"]}:
                centre=np.rint((SORTIES[nom]-ORIGINE)/PAS).astype(int)
                zone=tuple(slice(max(0,c-7),min(s,c+8)) for c,s in zip(centre,DIM))
                marge[zone]=1000.
            np.minimum(libre,marge,out=libre)
        champ=np.minimum(champ_mobile,gaine[groupe(t)])
        debut,fin=SORTIES[t["de"]],SORTIES[t["vers"]]
        for strict in (True,False):
            trajet,_,_=chemin(champ,debut,fin,t["rayon_enveloppe_mm"],libre,strict)
            if trajet:
                t["points_mm"]=trajet
                break
        if not trajet:raise ValueError(f"Passage de la gaine barré entre {t['de']} et {t['vers']}")
    return traces


def mesurer_jeux(traces,nuage):
    arbres={k:cKDTree(v) for k,v in nuage.items()}
    for t in traces:
        p=np.array(t["points_mm"]);vect=np.diff(p,axis=0)
        longueur=np.linalg.norm(vect,axis=1)
        n=max(1,int(np.ceil(longueur.max()/.20)))
        points=(p[:-1,None]+np.linspace(0,1,n+1)[None,:,None]*vect[:,None]).reshape(-1,3)
        d=arbres[groupe(t)].query(points)[0].reshape(-1,n+1)
        valeur=(d.min(axis=1)-longueur/(2*n)).min()-INCERTITUDE-4.5-t["rayon_enveloppe_mm"]
        t["jeu_gaine_cycle_gestes_mm"]=float(np.floor(valeur*100)/100)
