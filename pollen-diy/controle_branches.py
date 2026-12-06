"""Contrôle indépendant des enveloppes de fils sur les polylignes livrées (mm)."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates


def segments_proches(p, ids, r, routes, sorties, marge):
    debut = np.flatnonzero(ids[:-1] == ids[1:])
    a,b = p[debut],p[debut+1]
    milieux = (a+b)/2
    distance = 2*np.max(r)+np.max(np.linalg.norm(b-a, axis=1))+marge
    candidats = cKDTree(milieux).query_pairs(distance, output_type="ndarray")
    i,j = debut[candidats].T
    differents = ids[i]!=ids[j]
    i,j = i[differents],j[differents]
    # Les terminaisons sur un même connecteur sont à sertir. Ne soustraire
    # que les segments entièrement dans la zone commune préexistante de 12 mm.
    garder = np.ones(len(i),dtype=bool)
    for nom,centre in sorties.items():
        membres = [k for k,t in enumerate(routes) if nom in (t["de"],t["vers"])]
        if len(membres)<2:continue
        proche = np.isin(ids,membres)&(np.linalg.norm(p-centre,axis=1)<12)
        garder &= ~(proche[i]&proche[i+1]&proche[j]&proche[j+1])
    i,j = i[garder],j[garder]
    proche = (np.linalg.norm((p[i]+p[i+1]-p[j]-p[j+1])/2,axis=1) <= r[i]+r[j]+marge+
              (np.linalg.norm(p[i+1]-p[i],axis=1)+np.linalg.norm(p[j+1]-p[j],axis=1))/2)
    return i[proche],j[proche]


def jeu_segments(p,i,j,r):
    a,b=p[i],p[j]
    u,v=p[i+1]-a,p[j+1]-b
    w=a-b
    dot=lambda x,y:np.einsum("ij,ij->i",x,y)
    uu,vv,uv=dot(u,u),dot(v,v),dot(u,v)
    uw,vw=dot(u,w),dot(v,w)
    denom=uu*vv-uv*uv
    s0=(uv*vw-vv*uw)/np.maximum(denom,1e-14)
    t0=(uu*vw-uv*uw)/np.maximum(denom,1e-14)
    zero=np.zeros(len(i));un=np.ones(len(i))
    clip=lambda a:np.clip(a,0.,1.)
    s=np.stack([zero,un,clip(-uw/np.maximum(uu,1e-14)),clip((uv-uw)/np.maximum(uu,1e-14)),s0])
    t=np.stack([clip(vw/np.maximum(vv,1e-14)),clip((vw+uv)/np.maximum(vv,1e-14)),zero,un,t0])
    vec=w+s[:,:,None]*u-t[:,:,None]*v
    ds=np.linalg.norm(vec,axis=2)
    ds[-1,(denom<1e-12)|(s0<0)|(s0>1)|(t0<0)|(t0>1)]=np.inf
    choix=ds.argmin(axis=0),np.arange(len(i))
    norme=ds[choix]
    return norme-r[i]-r[j],s[choix],t[choix],vec[choix]/np.maximum(norme,1e-10)[:,None]


def vecteurs(traces):
    coords=[np.asarray(t["points_mm"],dtype=float) for t in traces]
    if any(p.ndim!=2 or len(p)<2 or p.shape[1]!=3 or not np.isfinite(p).all() for p in coords):
        raise ValueError("Branche absente ou coordonnées invalides")
    ids=np.repeat(np.arange(len(traces)),[len(p) for p in coords])
    rayons=np.asarray([t["rayon_enveloppe_mm"] for t in traces])[ids]
    return np.concatenate(coords),ids,rayons


def mesurer(traces,champ,origine,pas,sorties):
    p,ids,r=vecteurs(traces)
    i,j=segments_proches(p,ids,r,traces,sorties,8.)
    sep,_,_,_=jeu_segments(p,i,j,r)
    for k,t in enumerate(traces):
        points=p[ids==k]
        masque=(ids[i]==k)|(ids[j]==k)
        jeu=sep[masque].min(initial=8.)
        t["jeu_entre_branches_borne_mm"]=float(np.floor(jeu*100)/100)
        t["espacement_branches_sur_grille"]=bool(jeu>0)
        # Milieux + extrémités, avec la même correction voxels que le routage.
        indices=np.linspace(0,1,7)
        e=points[:-1,None]+np.diff(points,axis=0)[:,None]*indices[None,:,None]
        ds=map_coordinates(champ,((e.reshape(-1,3)-origine)/pas).T,order=1,mode="nearest")
        l=np.linalg.norm(np.diff(points,axis=0),axis=1)
        marge=(ds.reshape(-1,len(indices)).min(axis=1)-l/12).min()-t["rayon_enveloppe_mm"]-pas*np.sqrt(3)/2
        t["marge_champ_mobile_mm"]=float(np.floor(marge*100)/100)
        for cle,bout,nom in (("approche_depart_mm",0,"de"),("approche_arrivee_mm",-1,"vers")):
            t[cle]=round(float(np.linalg.norm(points[bout]-sorties[t[nom]])),2)
    return sep,i,j
