"""Trajectoires du prototype Pollen équipé de MG90S. Angles de commande en radians."""
import numpy as np
from scipy.spatial.transform import Rotation
from verifier import mj
from levee import chemin_rotules, levee_verticale

ANTENNES_EVEIL=np.deg2rad([-6.,4.])
SOMMEIL=np.r_[0.,np.tile([-.78,.78],3),np.deg2rad([-178.,178.])]
APPUI=np.deg2rad([0.,-40.60,33.95,-43.25,39.57,-26.46,42.98,-179.3,179.7])
# Variante de comparaison avec le clip Pollen. Même calibration des antennes.
APPUI_VIDEO = np.deg2rad([0., -37.50205426, 57.69460012, -21.61061231, 15.35740994,
                          -48.59092288, 40.83048405, -179.3, 179.7])


def antennes_successives(depart,arrivee,u,reveil=False):
    phases=np.clip([u/.47,(u-.53)/.47],0.,1.)
    if reveil:
        phases=phases[::-1]
    return depart+(arrivee-depart)*phases**2*(3.-2.*phases)


class Pilotage:
    def __init__(self,m,d,trajet):
        self.m,self.d,self.trajet=m,d,trajet
        joints=m.actuator_trnid[:,0]
        self.q=m.jnt_qposadr[joints]
        self.v=m.jnt_dofadr[joints[1:7]]
        self.limites=m.jnt_range[joints[1:7]].T
        self.integrale=np.zeros(6)
        self.dt=8*m.opt.timestep

    def avancer(self,cible,antennes,yaw=0.,vertical=False):
        m,d=self.m,self.d
        erreur=cible-d.qpos[self.q[1:7]]
        kp,ki,kd=(0.,8.,0.) if vertical else (2.,5.,.30)
        self.integrale=np.clip(self.integrale+self.dt*ki*erreur,-.4,.4)
        angles=np.clip(cible+kp*erreur+self.integrale-kd*d.qvel[self.v],*self.limites)
        d.ctrl[:]=np.r_[yaw,angles,antennes]
        mj.mj_step(m,d,nstep=8)
        mj.mj_forward(m,d)
        if self.trajet is not None:
            self.trajet.append(d.qpos.copy())


def poser_sur_coque(m, d, trajet, pose):
    """Finir le dodo au-dessus du bord commun, puis décharger les six MG90S."""
    if pose.shape != (m.nq,) or not np.isfinite(pose).all():
        raise ValueError("Pose de référence de la coque invalide")
    chemin, erreur = levee_verticale(m, pose, 16., .25, tolerance_deg=.01)
    if erreur:
        raise ValueError(erreur)
    pilote = Pilotage(m, d, trajet)
    depart = d.qpos[pilote.q[1:7]].copy()
    antennes = APPUI_VIDEO[-2:]
    debut_antennes = d.qpos[pilote.q[-2:]].copy()
    for u in np.linspace(0, 1, 435):
        s = u*u*(3-2*u)
        pilote.avancer(depart+s*(chemin[-1][1]-depart),
                       antennes_successives(debut_antennes, antennes, u), vertical=True)
    for _ in range(135):
        pilote.avancer(chemin[-1][1], antennes, vertical=True)
    pilote.integrale[:] = 0.
    for _, angles in reversed(chemin):
        for _ in range(7):
            pilote.avancer(angles, antennes, vertical=True)
    # Revenir à la consigne de pose sans conserver la correction intégrale.
    for i in range(75):
        correction = pilote.integrale * max(0., 1.-i/60)
        angles = np.clip(pose[pilote.q[1:7]]+correction, *pilote.limites)
        d.ctrl[:] = np.r_[0., angles, antennes]
        mj.mj_step(m, d, nstep=8)
        if trajet is not None:
            trajet.append(d.qpos.copy())
    mj.mj_forward(m, d)


def reveiller(m,d,eveil,trajet):
    """Décoller verticalement puis retrouver la pose mémorisée à l'éveil initial."""
    pilotage=Pilotage(m,d,trajet)
    initiale=d.site('head').xpos.copy()
    cible=mj.MjData(m)
    cible.qpos[:]=eveil
    mj.mj_forward(m,cible)
    pose_ref=cible.site('head')
    haut=d.site('head')
    phases=[]
    # Une butée souple MuJoCo peut dépasser de quelques millièmes de degré
    # au repos. Pilotage.avancer borne chaque commande à la course physique.
    commandes,erreur=levee_verticale(m,d.qpos.copy(),12.,.25,tolerance_deg=.01)
    if erreur:
        raise ValueError(erreur)
    anciens=d.qpos[pilotage.q].copy()
    for _,angles in commandes:
        for _ in range(6):
            pilotage.avancer(angles,anciens[-2:],anciens[0],vertical=True)
            phases.append(1000*haut.xpos.copy())
    fin_levee=1000*(haut.xpos-initiale)
    cible_moteurs=eveil[pilotage.q[1:7]]
    for u in np.linspace(0,1,160):
        s=u*u*(3.-2.*u)
        pilotage.avancer(angles+s*(cible_moteurs-angles),
                         antennes_successives(anciens[-2:],ANTENNES_EVEIL,u,reveil=True),(1-s)*anciens[0])
        phases.append(1000*haut.xpos.copy())
    def ecarts():
        angle=Rotation.from_matrix(pose_ref.xmat.reshape(3,3).T@haut.xmat.reshape(3,3)).magnitude()
        return 1000*np.linalg.norm(haut.xpos-pose_ref.xpos),np.degrees(angle)
    stable=0
    for _ in range(1800):
        pilotage.avancer(cible_moteurs,ANTENNES_EVEIL)
        phases.append(1000*haut.xpos.copy())
        dist,angle=ecarts()
        stable=stable+1 if dist<=.35 and angle<=.40 else 0
        if stable*pilotage.dt>=1.:
            break
    return phases,dict(translation_mm=round(dist,3),orientation_deg=round(angle,3),
        maintien_conforme_s=round(stable*pilotage.dt,2),temps_s=round(len(phases)*pilotage.dt,2),
        levee_verticale_mm=fin_levee.round(3).tolist())


def gestes(m,eveil,consignes):
    """Tester les mouvements expressifs autour du neutre, dans le repère tête."""
    d=mj.MjData(m)
    d.qpos[:]=eveil
    mj.mj_forward(m,d)
    haut=d.site('head')
    origine=haut.xpos.copy()
    ref=haut.xmat.reshape(3,3).copy()
    attaches=np.array([d.site(f'closing_{i}_2').xpos for i in range(1,6)]+[d.joint('passive_7').xanchor])
    traces={}
    mesures={}
    for nom,(axe,amplitude) in consignes.items():
        cadre=ref[:,axe]
        recul = (nom == 'oui+' and
                 mj.mj_name2id(m, mj.mjtObj.mjOBJ_NUMERIC, "assise_coque_commune") >= 0)
        # Pour dire non, le lacet du socle accompagne la rotation du cou.
        part_cou=.55 if axe==2 else 1.
        def orientation(degre):
            r=Rotation.from_rotvec(cadre*np.deg2rad(degre*part_cou)).as_matrix()
            mouvement = (attaches-origine)@(r-np.eye(3)).T
            if recul:
                # Accompagner la flexion pour que le menton passe derrière le bord.
                mouvement[:,0] -= .0095 * degre / amplitude
            return mouvement
        pas = 133 if recul else 81
        trajet,raison=chemin_rotules(m,eveil,((a,orientation(a)) for a in np.linspace(0,amplitude,pas)),0.)
        if raison:
            raise ValueError(nom+' : '+raison)
        # Chaque geste part du même état d'éveil, sans téléportation dans le geste.
        mj.mj_resetData(m,d)
        d.qpos[:]=eveil
        mj.mj_forward(m,d)
        poses=[]
        pilotage=Pilotage(m,d,poses)
        effectifs=[]
        relatifs=[]
        for degre,angles in trajet+[trajet[-1]]*48+trajet[::-1]+[trajet[0]]*48:
            pilotage.avancer(angles,ANTENNES_EVEIL,yaw=np.deg2rad(degre*(1.-part_cou)))
            rot=Rotation.from_matrix(ref.T@haut.xmat.reshape(3,3)).as_rotvec()
            effectifs.append(np.degrees(rot[axe]))
            sans_socle=Rotation.from_rotvec([0.,0.,-d.joint('yaw_body').qpos.item()]).as_matrix()
            local=Rotation.from_matrix(ref.T@sans_socle@haut.xmat.reshape(3,3)).as_rotvec()
            relatifs.append(np.degrees(local[axe]))
        mesures[nom]=dict(consigne_deg=amplitude,atteint_deg=round(max(effectifs,key=abs),2),
                          cou_seul_deg=round(max(relatifs,key=abs),2))
        traces[nom]=poses
    return traces,mesures
