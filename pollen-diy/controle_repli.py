"""Enveloppe dans les axes du pied et jeux des deux antennes entières, en millimètres."""
import numpy as np
from scipy.spatial import ConvexHull
from verifier import mj, geometrie, monde, solide


def enveloppe(m, poses):
    d=mj.MjData(m)
    mj.mj_forward(m,d)
    sommets={}
    for i in range(m.ngeom):
        if not m.geom_bodyid[i] or m.geom_group[i]==3:
            continue
        v,_=geometrie(m,i)
        sommets[i]=v[ConvexHull(v).vertices]
    bornes=np.full((2,3),-np.inf)
    depassements={}
    for q in poses:
        d.qpos[:]=q
        mj.mj_kinematics(m,d)
        for i,v in sommets.items():
            points=monde(d,i,v)
            ext=np.array([-points.min(0),points.max(0)])
            bornes=np.maximum(bornes,ext)
            if np.any(ext[:,:2]>77.505):
                n=m.geom(i).name or m.mesh(m.geom_dataid[i]).name
                nom=m.body(m.geom_bodyid[i]).name+'/'+n
                depassements[nom]=np.maximum(depassements.get(nom,np.zeros((2,2))),ext[:,:2]-77.5)
    return dict(poses=len(poses),minimum_mm=(-bornes[0]).round(4).tolist(),maximum_mm=bornes[1].round(4).tolist(),
                dimensions_mm=bornes.sum(0).round(3).tolist(),
                debord_mm={n:a.round(3).tolist() for n,a in depassements.items()})


def jeux_antennes(m,poses):
    """Distances entre les maillages rechargés, plafonnées à 2 mm. Mesure à chaque pose."""
    d=mj.MjData(m)
    tiges=[]
    coques=[]
    maillages={}
    for i in range(m.ngeom):
        if m.geom_dataid[i]<0 or m.geom_group[i]==3:
            continue
        n=m.mesh(m.geom_dataid[i]).name
        if n=='antenna':
            tiges.append(i)
        elif n in ('body_down_3dprint','body_top_3dprint','head_back_3dprint','head_front_3dprint','head_mic_3dprint'):
            coques.append(i)
        else:
            continue
        maillages[i]=solide(*geometrie(m,i))
    if len(tiges)!=2 or len(coques)!=5:
        raise ValueError("Maillages d'antenne ou de coque manquants")
    couples=[(i,o) for i in tiges for o in coques]+[tuple(tiges)]
    minimum={couple:2. for couple in couples}
    for q in poses:
        d.qpos[:]=q
        mj.mj_kinematics(m,d)
        for i,o in couples:
            if minimum[i,o]==0.:
                continue
            r=d.geom_xmat[o].reshape(3,3).T
            transfo=np.c_[r@d.geom_xmat[i].reshape(3,3),1000*r@(d.geom_xpos[i]-d.geom_xpos[o])]
            minimum[i,o]=min(minimum[i,o],maillages[i].transform(transfo).min_gap(maillages[o],minimum[i,o]))
    return {m.joint(m.body(m.geom_bodyid[i]).jntadr.item()).name+'/'+m.mesh(m.geom_dataid[o]).name:
            float(np.floor(1000*v)/1000) for (i,o),v in minimum.items()}
