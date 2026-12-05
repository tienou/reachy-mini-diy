"""Longueur géométrique et jeux d'une boucle USB entre corps et tête."""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq

from verifier import mj

# Centres des deux extrémités et des guides droits (gabarit de faisceau Ø9).
CORPS = np.array([[-22.,38.,81.],[-21.,36.,89.],[-19.5,34.,99.]])
TETE = np.array([[-10.,9.,187.],[-10.,6.,194.],[-10.4,4.2,201.],[-11.,1.,207.],
                 [-14.6,.1,214.],[-20.,-.8,221.]]) - [0.,0.,172.1316]


def longueur(courbe):
    return np.linalg.norm(np.diff(courbe,axis=0),axis=1).sum()


def mesurer(m, poses, libre=180.):
    """La flèche d'un arc latéral règle la longueur entre deux reprises fixes."""
    d=mj.MjData(m)
    mj.mj_forward(m,d)
    corps=d.body('body_down_3dprint')
    R0=corps.xmat.reshape(3,3).copy()
    P0=1000*corps.xpos.copy()
    borne=0.
    rayon_min=np.inf
    jeu_biellettes=np.inf
    impossibles=0
    # Une base de splines fixe fait varier la course sans déplacer les guides.
    noeuds=np.array([0,8.5,19,51,83,104,111,118,125,132,139])
    base=CubicSpline(noeuds,np.eye(len(noeuds)),bc_type='natural')(np.linspace(0,139,220))
    for q in poses:
        d.qpos[:]=q
        mj.mj_kinematics(m,d)
        R=R0@corps.xmat.reshape(3,3).T
        def vers_corps(points):
            return 1000*(points-corps.xpos)@R.T+P0
        tete=d.site('head')
        haut=TETE@(R@tete.xmat.reshape(3,3)).T+vers_corps(tete.xpos)
        delta=haut[0]-CORPS[-1]
        borne=max(borne,longueur(CORPS)+np.linalg.norm(delta)+longueur(haut))
        def courbe(fleche):
            milieu=CORPS[-1]+np.array([.32,.68])[:,None]*delta
            milieu+=np.array([-.57,.82,0.])*fleche
            return base@np.vstack([CORPS,milieu,haut])
        if longueur(courbe(0.))>libre or longueur(courbe(95.))<libre:
            impossibles+=1
            continue
        fleche=brentq(lambda f:longueur(courbe(f))-libre,0,95)
        cable=courbe(fleche)
        a,b=np.diff(cable,axis=0)[:-1],np.diff(cable,axis=0)[1:]
        aire=np.linalg.norm(np.cross(a,b),axis=1)
        rayons=np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)*np.linalg.norm(a+b,axis=1)/(2*np.maximum(aire,1e-12))
        rayon_min=min(rayon_min,rayons.min())
        for j in range(1,7):
            debut=vers_corps(d.joint(f'passive_{j}').xanchor)
            fin=vers_corps(d.site(f'closing_{j}_1').xpos if j<6 else d.joint('passive_7').xanchor)
            axe=fin-debut
            t=np.clip((cable-debut)@axe/(axe@axe),0,1)
            dist=np.linalg.norm(cable-debut-t[:,None]*axe,axis=1)
            jeu_biellettes=min(jeu_biellettes,(dist-4.5-1.5).min())
    return dict(longueur_testee_mm=libre, minimum_geometrique_mm=round(borne,2),
                poses_impossibles=impossibles, poses=len(poses),
                rayon_mini_mm=round(rayon_min,2),jeu_tiges_mm=round(jeu_biellettes,2))
