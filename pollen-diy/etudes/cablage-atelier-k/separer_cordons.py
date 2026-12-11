"""Écarter les rubans voisins dans la marge disponible du torse, coordonnées en mm."""
import json
import numpy as np
from scipy import ndimage, optimize, sparse
from scipy.spatial import cKDTree
from routage_connecteurs import ORIGINE, PAS, BUILD, DEST


def ajuster():
    chemins=json.loads(DEST.read_bytes())
    noms=list(chemins)
    lignes=[np.array(chemins[n]) for n in noms]
    origine=np.concatenate(lignes)
    groupe=np.repeat(np.arange(len(noms)),[len(p) for p in lignes])
    centre=origine.copy()
    # Immobiliser la géométrie des fiches et les extrémités d'accostage.
    libre=np.ones(len(origine),bool)
    segments=[]
    offsets=np.r_[0,np.cumsum([len(p) for p in lignes])]
    for k,(i,j) in enumerate(zip(offsets[:-1],offsets[1:])):
        libre[i:i+(48 if noms[k]=="USB" else 3)]=False
        libre[j-1]=False
        segments.extend(range(i,j-1))
    segments=np.array(segments)
    milieu=segments[np.isin(segments+1,segments)]+1
    with np.load(BUILD/"champ-connecteurs-surfaces-k.npz") as ar:
        champs=[ar["fixes"],ar["mobiles"]]
    gradients=[np.gradient(c,PAS) for c in champs]
    for iteration in range(7):
        deltas=[];idx=[];rayons=[]
        for k,(i,j) in enumerate(zip(offsets[:-1],offsets[1:])):
            p=centre[i:j]
            ts=np.gradient(p,axis=0);ts/=np.linalg.norm(ts,axis=1)[:,None]
            x=np.array([-.458,.8889,.0071])
            for t in range(len(p)):
                x=x-ts[t]*(x@ts[t]);x/=np.linalg.norm(x)
                large=np.cross(ts[t],x)
                if noms[k]=="USB":
                    section=[(np.zeros(3),2.72)]
                else:
                    section=[(s*large,1.48) for s in (-2.58,-.86,.86,2.58)]
                for d,r in section:
                    idx.append(i+t);deltas.append(d);rayons.append(r)
        idx=np.array(idx);deltas=np.array(deltas);rayons=np.array(rayons)
        graines=centre[idx]+deltas
        pp=cKDTree(graines).query_pairs(9,output_type="ndarray")
        a,b=pp.T
        sep=groupe[idx[a]]!=groupe[idx[b]]
        a,b=a[sep],b[sep]
        ij=np.r_[idx[a],idx[b]]
        dg0=origine[segments+1]-origine[segments]
        dc0=origine[milieu-1]-2*origine[milieu]+origine[milieu+1]
        def calcul(z):
            p=centre.copy();p[libre]=z.reshape(-1,3)
            g=np.zeros_like(p)
            diff=p-origine
            cout=.022*(diff*diff).sum()
            g+=.044*diff
            d=p[segments+1]-p[segments]-dg0
            cout+=1.3*(d*d).sum()
            g[segments+1]+=2.6*d;g[segments]-=2.6*d
            d=p[milieu-1]-2*p[milieu]+p[milieu+1]-dc0
            cout+=1.4*(d*d).sum()
            g[milieu-1]+=2.8*d;g[milieu+1]+=2.8*d;g[milieu]-=5.6*d
            samples=p[idx]+deltas
            diff=samples[a]-samples[b]
            normes=np.sqrt(np.einsum("ij,ij->i",diff,diff)+1.e-10)
            manque=np.minimum(0,normes-rayons[a]-rayons[b]-.7)
            cout+=1.6*(manque*manque).sum()
            dg=(3.2*manque/normes)[:,None]*diff
            for ax in range(3):
                g[:,ax]+=np.bincount(ij,weights=np.r_[dg[:,ax],-dg[:,ax]],minlength=len(p))
            coords=(samples-ORIGINE).T/PAS
            for champ,grad,marge in zip(champs,gradients,(1.0,4.4)):
                jeux=ndimage.map_coordinates(champ,coords,order=1,mode="nearest")
                error=np.minimum(0,jeux-rayons-marge)
                cout+=.9*(error*error).sum()
                for ax in range(3):
                    direction=ndimage.map_coordinates(grad[ax],coords,order=1,mode="nearest")
                    g[:,ax]+=np.bincount(idx,weights=1.8*error*direction,minlength=len(p))
            return cout,g[libre].ravel()
        z=optimize.minimize(calcul,centre[libre].ravel(),jac=True,method="L-BFGS-B",options={"maxiter":75,"ftol":1.e-8})
        centre[libre]=z.x.reshape(-1,3)
    for k,(i,j) in enumerate(zip(offsets[:-1],offsets[1:])):
        chemins[noms[k]]=centre[i:j].round(5).tolist()
    DEST.write_text(json.dumps(chemins,separators=(",",":"))+"\n",encoding="utf-8")


if __name__=="__main__":
    ajuster()
