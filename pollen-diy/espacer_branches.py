"""Ajustement continu des tracés entre les prises dans le champ de distance balayé."""
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import minimize
from scipy.spatial import cKDTree


def distances_segments(p, q, a, b):
    """Distance exacte de p→q à a→b, pour chaque couple de segments."""
    u,v=q-p,b-a
    w=p-a
    dot=lambda a,b: np.einsum("ij,ij->i",a,b)
    uu,vv,uv=dot(u,u),dot(v,v),dot(u,v)
    uw,vw=dot(u,w),dot(v,w)
    def distance_point(point,base,vect,long2):
        f=np.clip(dot(point-base,vect)/np.maximum(long2,1e-14),0,1)
        return np.linalg.norm(point-base-f[:,None]*vect,axis=1)
    d=np.minimum.reduce([distance_point(p,a,v,vv),distance_point(q,a,v,vv),
                         distance_point(a,p,u,uu),distance_point(b,p,u,uu)])
    det=uu*vv-uv*uv
    s=(uv*vw-vv*uw)/np.maximum(det,1e-14)
    t=(uu*vw-uv*uw)/np.maximum(det,1e-14)
    inside=(det>1e-12)&(s>=0)&(s<=1)&(t>=0)&(t<=1)
    d[inside]=np.minimum(d[inside], np.linalg.norm((w+s[:,None]*u-t[:,None]*v)[inside],axis=1))
    return d


def espacer(traces, champ, origine, pas, sorties):
    # Échantillons d'arcs rapprochés pour contrôler aussi l'entre-deux des cellules.
    pts, ids, segments, ancrages = [], [], [], []
    for i, t in enumerate(traces):
        if not t["points_mm"]:
            continue
        p = np.asarray(t["points_mm"], dtype=float)
        cumul = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        abscisse = np.linspace(0, cumul[-1], int(np.ceil(cumul[-1]/1.1))+1)
        e = np.column_stack([np.interp(abscisse, cumul, col) for col in p.T])
        debut = len(pts)
        pts.extend(e)
        ids.extend([i]*len(e))
        segments.extend(range(debut+1, debut+len(e)-1))
        ancrages.extend([debut, debut+len(e)-1])
    p0, ids, mid = np.asarray(pts), np.asarray(ids), np.asarray(segments)
    rayons = np.array([t["rayon_enveloppe_mm"] for t in traces])[ids]
    paires = cKDTree(p0).query_pairs(18., output_type="ndarray")
    i, j = paires[ids[paires[:,0]]!=ids[paires[:,1]]].T
    # Un point commun désigne le même connecteur ou la même reprise de faisceau.
    # Les fiches JR distinctes gardent leur propre enveloppe jusqu'au bornier.
    exclure = np.zeros(len(i), dtype=bool)
    for nom in sorties:
        liees = [k for k,t in enumerate(traces) if nom in (t["de"],t["vers"])]
        if len(liees)<2:continue
        voisins = np.isin(ids,liees) & (np.linalg.norm(p0-sorties[nom],axis=1)<12)
        exclure |= voisins[i] & voisins[j]
    i,j = i[~exclure],j[~exclure]
    champ = champ.astype(np.float32)
    def distance_grad(p):
        coords = ((p-origine)/pas).T
        def lire(c):return map_coordinates(champ,c,order=1,mode="nearest")
        grad = np.column_stack([(lire(coords+delta)-lire(coords-delta))/(.12*pas)
                                for delta in np.eye(3)[:,:,None]*.06])
        return lire(coords), grad
    def cout(v):
        p=v.reshape(-1,3)
        delta=p-p0
        valeur=.04*np.sum(delta*delta)
        grad=.08*delta
        deb=np.flatnonzero(ids[1:]==ids[:-1])
        allonge=(p[deb+1]-p[deb])-(p0[deb+1]-p0[deb])
        valeur+=1.2*np.sum(allonge*allonge)
        grad[deb+1]+=2.4*allonge
        grad[deb]-=2.4*allonge
        courbe=p[mid-1]+p[mid+1]-2*p[mid]
        valeur+=.17*np.sum(courbe*courbe)
        for k,w in ((-1,.34),(0,-.68),(1,.34)):
            grad[mid+k]+=w*courbe
        d,g=distance_grad(p)
        e=np.minimum(d-rayons-2.15,0)
        valeur+=24*np.sum(e*e)
        grad+=48*e[:,None]*g
        dv=p[i]-p[j]
        normes=np.maximum(np.linalg.norm(dv,axis=1),1e-8)
        e=np.minimum(normes-rayons[i]-rayons[j]-1.2,0)
        valeur+=np.sum(e*e)
        viol=e<0
        forces=(2*e[viol]/normes[viol])[:,None]*dv[viol]
        for axe in range(3):
            grad[:,axe]+=np.bincount(i[viol],forces[:,axe],len(p))-np.bincount(j[viol],forces[:,axe],len(p))
        return valeur,grad.ravel()
    bornes=np.full_like(p0,2.4)
    bornes[ancrages]=.45
    rng=np.random.default_rng(42)
    depart=p0+rng.uniform(-.08,.08,p0.shape)
    optimum=minimize(cout,depart.ravel(),jac=True,method="L-BFGS-B",
                     bounds=list(zip((p0-bornes).ravel(),(p0+bornes).ravel())),
                     options={"maxiter":130,"ftol":1e-9})
    p=optimum.x.reshape(-1,3).round(3)
    segments=(i<len(p)-1)&(j<len(p)-1)
    i,j=i[segments],j[segments]
    segments=(ids[i]==ids[i+1])&(ids[j]==ids[j+1])
    i,j=i[segments],j[segments]
    seps=distances_segments(p[i],p[i+1],p[j],p[j+1])-rayons[i]-rayons[j]
    paroi=distance_grad(p)[0]-rayons
    for k,t in enumerate(traces):
        if not t["points_mm"]:continue
        pts=p[ids==k]
        longueur=np.linalg.norm(np.diff(pts,axis=0),axis=1)
        liens=(ids[i]==k)|(ids[j]==k)
        # Bornes conservatrices par échantillonnage et marge demi-diagonale du voxel.
        if liens.any():
            dist=seps[liens]
            t["jeu_entre_branches_borne_mm"]=round(float(dist.min()),2)
        t["marge_champ_mobile_mm"]=round(float(paroi[ids==k].min()-pas*np.sqrt(3)/2-longueur.max()/2),2)
        t["points_mm"]=pts.tolist()
        t["espacement_branches_sur_grille"]=t.get("jeu_entre_branches_borne_mm",1)>0
        for n,bout in (("depart",0),("arrivee",-1)):
            connecteur=t["de"] if bout==0 else t["vers"]
            t["approche_"+n+"_mm"]=round(float(np.linalg.norm(pts[bout]-sorties[connecteur])),1)
    return traces
