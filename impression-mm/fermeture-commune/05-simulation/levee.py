"""Vérifier la course d'une levée verticale des six rotules depuis le repos passif."""
import numpy as np
from verifier import mj


def chemin_rotules(m, pose, deplacements, tolerance_deg=.1):
    d=mj.MjData(m)
    d.qpos[:]=pose
    mj.mj_forward(m,d)
    axes=[d.joint(f'stewart_{i}') for i in range(1,7)]
    pivot=np.array([j.xanchor.copy() for j in axes])
    axe=np.array([j.xaxis.copy() for j in axes])
    q=np.array([j.qpos.item() for j in axes])
    bas=np.array([d.joint(f'passive_{i}').xanchor for i in range(1,7)])
    haut=np.array([d.site(f'closing_{i}_2').xpos for i in range(1,6)]+[d.joint('passive_7').xanchor])
    rayon=bas-pivot
    centre=pivot+axe*np.sum(rayon*axe,axis=1)[:,None]
    radial=bas-centre
    tangent=np.cross(axe,radial)
    limites=np.array([m.joint(f'stewart_{i}').range for i in range(1,7)])
    lignes=[]
    for h,deplacement in deplacements:
        cible=haut+deplacement
        v=cible-centre
        a=np.sum(v*radial,axis=1)
        b=np.sum(v*tangent,axis=1)
        c=(np.sum(v*v+radial*radial,axis=1)-.085**2)/(2*np.hypot(a,b))
        if np.any(abs(c)>1.000001):
            return lignes, f'À {h:g} mm, biellette hors de portée'
        phi=np.arctan2(b,a)
        delta=np.arccos(np.clip(c,-1,1))
        solutions=q+(np.stack([phi+delta,phi-delta])+np.pi)%(2*np.pi)-np.pi
        # Continuer la branche présente dans le mécanisme. Un changement de
        # branche forcerait le palonnier à traverser la position singulière.
        precedent=lignes[-1][1] if lignes else q
        angles=solutions[np.argmin(abs(solutions-precedent),axis=0),np.arange(6)]
        ecart=np.maximum(limites[:,0]-angles,angles-limites[:,1])
        if ecart.max()>np.deg2rad(tolerance_deg):
            j=ecart.argmax()
            return lignes,f'À {h:g} mm, axe {j+1} hors butée de {np.rad2deg(ecart[j]):.1f} degrés'
        lignes.append((h,angles))
    return lignes, None


def levee_verticale(m, pose, hauteur_max=12, pas=.25, tolerance_deg=.1):
    chemin=((h,np.array([0.,0.,h/1000])) for h in np.arange(0,hauteur_max+pas/2,pas))
    return chemin_rotules(m,pose,chemin,tolerance_deg)

def essayer(m, pose_repos, trajet=None):
    """Essai sur le modèle muni des paramètres MG90S et de ses encodeurs virtuels."""
    d=mj.MjData(m)
    d.qpos[:]=pose_repos
    mj.mj_forward(m,d)
    depart=d.site('head').xpos.copy()
    adresses=m.jnt_qposadr[m.actuator_trnid[:,0]]
    antennes=d.qpos[adresses[-2:]].copy()
    commandes,erreur=levee_verticale(m,pose_repos)
    if erreur:
        return {'trajet_accessible':False,'raison':erreur}
    integrale=np.zeros(6)
    points=[]
    for _,angles in commandes:
        for _ in range(6):
            ecart=angles-d.qpos[adresses[1:7]]
            integrale=np.clip(integrale+ecart*8*m.opt.timestep,-.25,.25)
            d.ctrl[:]=np.r_[0,angles+integrale,antennes]
            mj.mj_step(m,d,nstep=8)
            mj.mj_forward(m,d)
            points.append((d.site('head').xpos-depart)*1000)
            if trajet is not None:
                trajet.append(d.qpos.copy())
    positions=np.array(points)
    indices=np.flatnonzero(positions[:,2]>=5.)
    derive=None
    if len(indices):
        derive=round(float(np.linalg.norm(positions[:indices[0]+1,:2],axis=1).max()),2)
    return dict(trajet_accessible=True,consigne_mm=12.,levee_mm=round(float(positions[-1,2]),2),
                ecart_horizontal_5mm=derive)
