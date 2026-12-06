"""Course maximale centrée pour régler la bride, puis essai sous effort MG90S."""
import numpy as np
from scipy.spatial.transform import Rotation
from levee import levee_verticale
from verifier import mj


def point_haut_geometrique(m, hauteur, angles):
    """Refermer réellement les six biellettes à la hauteur calculée, sans gravité."""
    d=mj.MjData(m)
    mj.mj_forward(m,d)
    position=d.site('head').xpos.copy()
    rotation=d.site('head').xmat.reshape(3,3).copy()
    def extremite(i):
        return d.site(f'closing_{i}_1').xpos if i<6 else d.joint('passive_7').xanchor
    cibles=np.array([extremite(i) for i in range(1,7)])+[0.,0.,hauteur/1000]
    for i,angle in enumerate(angles,1):
        d.joint(f'stewart_{i}').qpos[:]=angle
    mj.mj_kinematics(m,d)
    for i,cible in enumerate(cibles,1):
        joint=d.joint(f'passive_{i}')
        cadre=d.xmat[m.jnt_bodyid[joint.id]].reshape(3,3)
        v=cadre.T@(extremite(i)-joint.xanchor)
        w=cadre.T@(cible-joint.xanchor)
        v/=np.linalg.norm(v)
        w/=np.linalg.norm(w)
        quat=np.r_[1.+v@w,np.cross(v,w)]
        joint.qpos[:]=quat/np.linalg.norm(quat)
    mj.mj_kinematics(m,d)
    joint=d.joint('passive_7')
    cadre=d.xmat[m.jnt_bodyid[joint.id]].reshape(3,3)
    correction=cadre.T@rotation@d.site('head').xmat.reshape(3,3).T@cadre
    joint.qpos[:]=np.roll(Rotation.from_matrix(correction).as_quat(),1)
    mj.mj_kinematics(m,d)
    cible=position+[0.,0.,hauteur/1000]
    np.testing.assert_allclose(d.site('head').xpos,cible,atol=1e-7)
    np.testing.assert_allclose(d.site('head').xmat.reshape(3,3),rotation,atol=1e-6)
    for i in range(1,6):
        np.testing.assert_allclose(d.site(f'closing_{i}_1').xpos,d.site(f'closing_{i}_2').xpos,atol=1e-6)
    return d.qpos.copy()


def extension_maximale(m):
    """Lever à plat, respecter les butées et distinguer réglage manuel et levée en charge."""
    d=mj.MjData(m)
    mj.mj_forward(m,d)
    depart=d.site('head').xpos.copy()
    trajet,limite=levee_verticale(m,m.qpos0,85.,.05,tolerance_deg=0.)
    if not trajet or not limite:
        raise ValueError("Limite de la levée centrée non trouvée")
    hauteur,angles=trajet[-1]
    geometrique=point_haut_geometrique(m,hauteur,angles)
    sequence=trajet[::8]+[trajet[-1]]*24
    adresses=m.jnt_qposadr[m.actuator_trnid[1:7,0]]
    bornes=m.jnt_range[m.actuator_trnid[1:7,0]]
    integrale=np.zeros(6)
    poses=[]
    for _,consigne in sequence+list(reversed(sequence)):
        for _ in range(6):
            ecart=consigne-d.qpos[adresses]
            integrale=np.clip(integrale+ecart*8*m.opt.timestep,-.25,.25)
            d.ctrl[:]=np.r_[0,np.clip(consigne+integrale,*bornes.T),0,0]
            mj.mj_step(m,d,nstep=8)
            mj.mj_forward(m,d)
            poses.append(d.qpos.copy())
        if len(poses)==6*len(sequence):
            mesure=1000*(d.site('head').xpos-depart)
    return geometrique,poses,dict(course_centree_mm=round(hauteur,2),pas_mm=.05,
        premiere_consigne_refusee=limite,altitude_reglage_mm=round(1000*depart[2]+hauteur,2),
        levee_maintenue_MG90S_xyz_mm=mesure.round(2).tolist(),poses_MG90S=len(poses))
