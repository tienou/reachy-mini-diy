"""Jeu d'un fil sur les maillages réels des biellettes. Toutes les cotes sont en mm."""
import numpy as np
from cao import M
from verifier import geometrie,mj,solide


def affiner(modele, poses, ids, trace):
    fil = np.array(trace["points_mm"])
    sphere = M.sphere(1,16)
    mesh = sphere.to_mesh64()
    triangles = mesh.vert_properties[mesh.tri_verts,:3]
    normales = np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    apotheme = np.min(abs(np.sum(normales*triangles[:,0],axis=1))/np.linalg.norm(normales,axis=1))
    rayon = (trace["rayon_enveloppe_mm"]+.001)/apotheme
    bouts = [sphere.scale(rayon).translate(p) for p in fil]
    troncons = [M.batch_hull([a,b]) for a,b in zip(bouts,bouts[1:])]
    bas,haut = np.minimum(fil[:-1],fil[1:])-rayon,np.maximum(fil[:-1],fil[1:])+rayon
    d = mj.MjData(modele)
    mj.mj_forward(modele,d)
    corps = d.body("body_down_3dprint")
    origine,base = 1000*corps.xpos.copy(),corps.xmat.reshape(3,3).copy()
    rotations,translations = [],[]
    for q in poses:
        d.qpos[:] = q
        mj.mj_kinematics(modele,d)
        rot = base @ corps.xmat.reshape(3,3).T
        rotations.append(rot @ d.geom_xmat[ids].reshape(-1,3,3))
        translations.append(1000*(d.geom_xpos[ids]-corps.xpos)@rot.T+origine)
    minimum = 3.06
    for j,g in enumerate(ids):
        v,f = geometrie(modele,g)
        volume = solide(v,f)
        rr,tt = np.array(rotations)[:,j],np.array(translations)[:,j]
        demi = np.ptp(v,axis=0)/2
        milieu = (v.max(0)+v.min(0))/2
        rayon_objet = np.linalg.norm(v,axis=1).max()
        debut = 0
        while debut<len(poses):
            fin = min(debut+64,len(poses))
            drift = np.linalg.norm(tt[debut:fin]-tt[debut],axis=1)
            drift += rayon_objet*np.linalg.norm(rr[debut:fin]-rr[debut],axis=(1,2))
            depasse = np.flatnonzero(drift>.10)
            n = int(depasse[0]) if len(depasse) else len(drift)
            marge = drift[:n].max()+.002
            rotation,translation = rr[debut],tt[debut]
            c = rotation@milieu+translation
            ext = abs(rotation)@demi+minimum+marge
            proches = np.where(np.all(haut>=c-ext,axis=1)&np.all(bas<=c+ext,axis=1))[0]
            if len(proches):
                obstacle = volume.transform(np.c_[rotation,translation])
                for i in proches:
                    jeu = troncons[i].min_gap(obstacle,minimum+marge)-marge
                    minimum = min(minimum,jeu)
            debut += n
    return float(np.floor(minimum*100)/100)
