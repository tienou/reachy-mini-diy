"""Comparaison élastique par éléments hexaédriques, maillages en mm et efforts en N."""
import argparse
import itertools
import json

import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.linalg import splu

from encoche import TRAVAIL, encoche, repere_et_cycle
from fixations import Montage, points
from cao import cyl
from platine import repere

def sieges(plaque):
    ref = Montage()
    appuis = []
    for numero in range(1, 7):
        joint = ref.d.joint(f"stewart_{numero}")
        axe = joint.xaxis.copy()
        p = 1000 * joint.xanchor
        x = np.array([0., 0., 1.])
        x -= axe * np.dot(x, axe)
        x /= np.linalg.norm(x)
        r = np.column_stack([x, np.cross(axe, x), axe])
        forme = ref.forme(f"mg90s_stewart_{numero}").transform(np.c_[r.T, -r.T @ p])
        niveaux = np.unique(np.round(points(forme)[:, 2], 3))
        for a,b in zip(niveaux, niveaux[1:]):
            if not 2.45 < b-a < 2.55:
                continue
            trous = [(l.min(0) + l.max(0))/2 for l in forme.slice((a+b)/2).to_polygons()
                     if np.allclose(np.ptp(l, axis=0), 2.2, atol=.12)]
            if len(trous) == 2:
                break
        else:
            raise ValueError(f"Oreilles S{numero}")
        for u,v in trous:
            section = cyl(u,v,2.1,a-.10,a-.02) - cyl(u,v,1.3,a-.12,a)
            portee = section.transform(np.c_[r,p])
            if (plaque ^ portee).volume() > .98 * portee.volume():
                pilote = (cyl(u,v,2.25,a-4.9,a-.02) - cyl(u,v,.85,a-5,a)).transform(np.c_[r,p])
                appuis.append((p + r @ np.array([u,v,a-2.4]), axe, portee, pilote))
    if len(appuis) != 6:
        raise ValueError("Six fixations hautes attendues")
    return appuis

def masque_voxels(piece, h, origine, taille):
    # Parité des intersections de la coupe exacte avec une ligne passant au centre des cellules.
    occ = np.zeros(taille, bool)
    for k in range(taille[2]):
        zs = origine[2]+(k+.5)*h
        polygones = piece.slice(zs).to_polygons()
        if not len(polygones):
            continue
        a = np.vstack(polygones)
        b = np.vstack([np.roll(l, -1, axis=0) for l in polygones])
        for j in range(taille[1]):
            y = origine[1]+(j+.5)*h
            idx = (a[:,1] > y) != (b[:,1] > y)
            sommets = a[idx]
            aretes = b[idx]-sommets
            croisements = np.sort(sommets[:,0] + (y-sommets[:,1])*aretes[:,0]/aretes[:,1])
            indices = np.ceil((croisements-origine[0])/h-.5).astype(int).clip(0,taille[0])
            for i, fin in indices.reshape(-1,2):
                occ[i:fin,j,k] = True
    return occ

def voxeliser(piece, h, origine, taille):
    occ=masque_voxels(piece,h,origine,taille)
    composantes, _ = ndimage.label(occ)
    volumes = np.bincount(composantes[occ])
    masque = composantes == np.argmax(volumes)
    return np.argwhere(masque), int(occ.sum()-masque.sum())

SOMMETS = np.array(list(itertools.product((0,1), repeat=3)))

def raideur_element(h, E=1500., nu=.35):
    # Élasticité linéaire isotrope et intégration de Gauss à huit points.
    lam = E*nu/((1+nu)*(1-2*nu))
    mu = E/(2*(1+nu))
    C = np.diag([2*mu]*3+[mu]*3)
    C[:3,:3] += lam
    K = np.zeros((24,24))
    signes = 2*SOMMETS-1
    for q in itertools.product((-1/np.sqrt(3),1/np.sqrt(3)),repeat=3):
        grads = np.stack([signes[:,i]*np.prod((1+signes*q)[:,[j for j in range(3) if j!=i]],axis=1)/(4*h)
                          for i in range(3)],axis=1)
        B=np.zeros((6,24))
        for n,(x,y,z) in enumerate(grads):
            B[:,3*n:3*n+3]=[[x,0,0],[0,y,0],[0,0,z],[y,x,0],[0,z,y],[z,0,x]]
        K+=B.T@C@B*(h/2)**3
    return K

def resoudre(piece, h, origine, taille, appuis):
    cellules, isoles=voxeliser(piece,h,origine,taille)
    grille,inv=np.unique((cellules[:,None,:]+SOMMETS).reshape(-1,3),axis=0,return_inverse=True)
    elem=inv.reshape(-1,8)
    xyz=origine+grille*h
    base=raideur_element(h)
    n=len(grille)
    cols=np.full((n,27),-1,dtype=np.int32)
    blocs=np.zeros((n,27,3,3))
    for j,u in enumerate(SOMMETS):
        for k,v in enumerate(SOMMETS):
            off=(v-u+1)@[9,3,1]
            cols[elem[:,j],off]=elem[:,k]
            blocs[elem[:,j],off]+=base[3*j:3*j+3,3*k:3*k+3]
    present=cols>=0
    ptr=np.r_[0,np.cumsum(present.sum(axis=1))]
    mat=sparse.bsr_matrix((blocs[present],cols[present],ptr),shape=(3*n,3*n)).tocsr()
    del blocs, cols
    def zone(centre,axe,radon,demi):
        delta=xyz-centre
        axial=delta@axe
        return (abs(axial)<demi)&(np.linalg.norm(delta-axial[:,None]*axe,axis=1)<radon)
    plots=[zone(c,a,2.5,2.3) for c,a,*_ in appuis]
    if min(map(np.sum,plots))<5:
        raise ValueError("Maillage insuffisant au droit des fixations")
    hp,r=repere("hp")
    hp_charge=zone(hp+r@[0,0,-13.35],r[:,2],8.3,1.4)
    immobile=np.logical_or.reduce([z for i,z in enumerate(plots) if i!=2])
    libres=np.flatnonzero(~np.repeat(immobile,3))
    forces=np.zeros((n,3,6))
    for i,masque in enumerate([plots[2],hp_charge]):
        for axe in range(3):
            forces[masque,axe,i*3+axe]=10./masque.sum()
    charges=forces.reshape(3*n,6)[libres]
    solveur=splu(mat[libres,:][:,libres].tocsc(),permc_spec="MMD_AT_PLUS_A")
    u=solveur.solve(charges)
    deflections=np.sum(charges*u,axis=0)/10
    return dict(pas_mm=h,cellules=len(cellules),volume_mm3=len(cellules)*h**3,cellules_isolees=isoles,
                deplacement_moyen_sous_10N_mm=deflections.round(6).tolist())

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("pas",type=float)
    ap.add_argument("--sans-radar",action="store_true")
    args=ap.parse_args()
    h=args.pas
    m,d,tr=repere_et_cycle()
    origine,candidate,_,reserve=encoche(m,d,tr)
    if args.sans_radar:
        from encoche import CAO
        from poche_dht import lire_stl
        torse = d.body("body_down_3dprint")
        transformation = np.c_[torse.xmat.reshape(3,3), 1000*torse.xpos]
        origine = lire_stl(CAO/"pieces/fixations/contreplaque-sans-retenue-radar.stl").transform(transformation)
        candidate = origine - reserve
    s=sieges(origine)
    bas=np.floor(np.array(origine.bounding_box()[:3])/h)*h-h
    taille=np.ceil((np.array(origine.bounding_box()[3:])-bas)/h).astype(int)+2
    sortie={"ordre":["S3 X","S3 Y","S3 Z","HP X","HP Y","HP Z"],"appuis_mm":[c.round(3).tolist() for c,*_ in s],
            "portee_apres_pct":[round(100*(candidate^f).volume()/f.volume(),3) for _,_,f,_ in s],
            "matiere_perdue_autour_avant_trou_mm3":[round(((origine-candidate)^pil).volume(),5) for _,_,_,pil in s]}
    for nom,p in [("avant",origine),("apres",candidate)]:
        sortie[nom]=resoudre(p,h,bas,taille,s)
        print(nom,sortie[nom],flush=True)
    variante = "-sans-radar" if args.sans_radar else ""
    (TRAVAIL/f"rigidite{variante}-{h}.json").write_text(json.dumps(sortie,indent=2)+"\n","utf8")
