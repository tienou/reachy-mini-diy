"""Acheminement depuis les amorces de 32 mm, dans le torse AliExpress K au neutre (mm)."""
import itertools
import json

import numpy as np
from PIL import Image, ImageChops, ImageDraw
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

from essai_bague import BUILD, HERE, ROOT, Etude, geometrie, mj, solide

DEST = ROOT / "pollen-diy/pieces/atelier-k/trajets-connecteurs.json"
POSES = BUILD / "variante-1.25/ancrages/cordons/poses.npz"
ORIGINE = np.array([-80., -80., 30.])
PAS = 1.5
DIM = (108,108,76)
TORSO = "body_down_3dprint"


def grille(e, series):
    fixes = np.zeros(DIM, bool)
    balayage = np.zeros(DIM, bool)
    for i in range(1, e.m.ngeom):
        if e.m.geom_type[i] != mj.mjtGeom.mjGEOM_MESH:
            continue
        corps = e.m.body(e.m.geom_bodyid[i]).name
        if corps not in (TORSO, "body_foot_3dprint"):
            continue
        v, f = geometrie(e.m, i)
        s = solide(v @ e.d.geom_xmat[i].reshape(3,3).T + e.d.geom_xpos[i]*1000, f)
        if s.is_empty():
            continue
        lo, hi = np.array(s.bounding_box()).reshape(2,3)
        if hi[2]<ORIGINE[2] or lo[2]>ORIGINE[2]+PAS*DIM[2]:
            continue
        surf = s.simplify(.12).refine_to_length(1.6).to_mesh().vert_properties[:,:3]
        ix = np.rint((surf-ORIGINE)/PAS).astype(int)
        ix = ix[((ix>=0)&(ix<DIM)).all(1)]
        fixes[tuple(ix.T)] = True
        for k in range(max(0,int(np.ceil((lo[2]-ORIGINE[2])/PAS))),
                       min(DIM[2],int((hi[2]-ORIGINE[2])/PAS)+1)):
            couche = Image.new("1", DIM[:2])
            for poly in s.slice(ORIGINE[2]+k*PAS+.001).to_polygons():
                if len(poly)<3:
                    continue
                masque = Image.new("1", DIM[:2])
                ImageDraw.Draw(masque).polygon(list(map(tuple,np.rint((poly-ORIGINE[:2])/PAS).astype(int))),fill=1)
                couche = ImageChops.logical_xor(couche,masque)
            fixes[:,:,k] |= np.asarray(couche).T
    # Le champ approché guide la recherche. Le contrôle final travaille sur les triangles.
    exemples = np.concatenate([q[np.linspace(0,len(q)-1,min(len(q),60),dtype=int)] for q in series.values()])
    rot, trans = e.trace(exemples)
    for j,i in enumerate(e.ids):
        if e.m.geom_bodyid[i] == e.torse.id:
            continue
        v,f = geometrie(e.m,i)
        s = solide(v,f).simplify(.25).refine_to_length(2.)
        pts = s.to_mesh().vert_properties[:,:3]
        for r,t in zip(rot[:,j],trans[:,j]):
            if t[2]-np.linalg.norm(v,axis=1).max()>145:
                continue
            cellules=np.rint((pts@r.T+t-ORIGINE)/PAS).astype(int)
            cellules=cellules[((cellules>=0)&(cellules<DIM)).all(1)]
            balayage[tuple(cellules.T)]=True
    x,y,z = np.indices(DIM)*PAS+ORIGINE[:,None,None,None]
    fixes |= (x*x+y*y>75**2)
    return [ndimage.distance_transform_edt(~mask)*PAS for mask in (fixes,balayage)]


def chemin(champ, mouvement, depart, arrivee, rayon, occupation):
    libre = (champ>=rayon+1.4)&(mouvement>=rayon+4.8)
    composantes,n=ndimage.label(libre)
    volumes=np.bincount(composantes.ravel(),minlength=n+1)
    volumes[0]=0
    cellules=np.argwhere(composantes==volumes.argmax())
    coords=ORIGINE+PAS*cellules
    tree=cKDTree(coords)
    _, (a,b)=tree.query([depart,arrivee])
    indices=np.full(DIM,-1,np.int32)
    indices[tuple(cellules.T)]=np.arange(len(cellules))
    ii=[];jj=[];poids=[]
    for delta in itertools.product((-1,0,1),repeat=3):
        if delta<=(0,0,0):
            continue
        voisins=cellules+delta
        p=np.flatnonzero(((voisins>=0)&(voisins<DIM)).all(1))
        q=indices[tuple(voisins[p].T)]
        ok=q>=0
        p,q=p[ok],q[ok]
        ii.append(p);jj.append(q)
        poids.append(np.linalg.norm(delta)*(1+1/np.maximum(champ[tuple(cellules[p].T)],.1)+4*np.maximum(0,rayon+.5-occupation[tuple(cellules[p].T)])))
    graphe=coo_matrix((np.concatenate(poids),(np.concatenate(ii),np.concatenate(jj))),shape=(len(coords),len(coords))).tocsr()
    dist,pre=dijkstra(graphe,indices=a,directed=False,return_predecessors=True)
    if not np.isfinite(dist[b]):
        raise ValueError("Aucun chemin")
    chaine=[b]
    while chaine[-1]!=a:
        chaine.append(pre[chaine[-1]])
    pts=np.vstack([depart,coords[chaine[::-1]],arrivee])
    # Deux passes de découpage des angles. Les extrémités restent sur les prises.
    for _ in range(2):
        pts=np.vstack([pts[0],np.stack([.75*pts[:-1]+.25*pts[1:],.25*pts[:-1]+.75*pts[1:]],axis=1).reshape(-1,3),pts[-1]])
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    return np.column_stack([np.interp(np.linspace(0,arc[-1],int(arc[-1]/2)+2),arc,v) for v in pts.T])


def destinations():
    # Carter des six MG90S : sortie nominale sur la petite face inférieure,
    # côté fond du moteur. La CAO ne dessine pas le caoutchouc du fournisseur.
    points={}
    for i,(angle,y) in enumerate([(240,10),(240,-10),(0,10),(0,-10),(120,10),(120,-10)]):
        a=np.deg2rad(angle)
        p=np.array([-67.5,y])
        xy=[[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]]@p
        points["JR"+str(2*i+1)]=[*xy,87.7]
    points.update(JR13=[-28.335,25.171,38.323],JR15=[46.15,35.94,133.4],JR17=[46.15,35.94,133.4],
                  USB=[-17.8,-67.25,52.65])
    return points


def calcul():
    e=Etude(ROOT/"pollen-diy/scene-compact-k.xml")
    cache=BUILD/"champ-connecteurs-surfaces-k.npz"
    if not cache.exists():
        with np.load(POSES) as series:
            fixes,mobiles=grille(e,series)
        np.savez_compressed(cache,fixes=fixes,mobiles=mobiles)
    with np.load(cache) as s:
        fixes,mobiles=s["fixes"],s["mobiles"]
    lignes=json.loads((HERE/"controle-jupe-cordons-125.json").read_bytes())["entrees"]["lignes_monde"]
    points=destinations()
    occupation=np.full(DIM,np.inf)
    resultat={}
    xyz=(np.indices(DIM).T*PAS+ORIGINE).reshape(-1,3)
    for n in ("USB","JR11","JR9","JR7","JR5","JR3","JR1","JR13","JR17","JR15"):
        rayon=2.675 if n=="USB" else np.hypot(1.025,3.625)
        depart=np.array(lignes[n][-1])
        tangent=depart-np.array(lignes[n][-2])
        tangent/=np.linalg.norm(tangent)
        # Prolongement tangent à la sortie du maillage de la fiche.
        entree=depart+tangent*(4 if n=="USB" else 7)
        route=chemin(fixes,mobiles,entree,points[n],rayon,occupation)
        route=np.vstack([depart,(depart+entree)/2,route])
        distance=cKDTree(route).query(xyz)[0].reshape(DIM[::-1]).T-rayon
        occupation=np.minimum(occupation,distance)
        resultat[n]=np.round(route,4).tolist()
        print(n,len(route),flush=True)
    DEST.write_text(json.dumps(resultat,separators=(",",":"))+"\n",encoding="utf-8")


if __name__=="__main__":
    calcul()
