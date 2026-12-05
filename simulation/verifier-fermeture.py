"""Contrôler le cycle commandé par l'Atelier et enregistrer ses poses pour la CAO."""
import argparse
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from verifier_repli import ControleAntennes
from voix import HERE, MouvementVocal


def bornes(m,d):
    bornes=[]
    for i in range(m.ngeom):
        if m.geom_group[i]==3 or m.geom_type[i]!=mj.mjtGeom.mjGEOM_MESH:
            continue
        j=m.mesh(m.geom_dataid[i])
        start=int(j.vertadr[0])
        pts=m.mesh_vert[start:start+int(j.vertnum[0])]@d.geom_xmat[i].reshape(3,3).T+d.geom_xpos[i]
        bornes.extend((pts.min(0),pts.max(0)))
    return np.array([np.min(bornes,axis=0),np.max(bornes,axis=0)])*1000


def verifier(trace=None,image=None):
    m=mj.MjModel.from_xml_path(str(HERE/'reachy_fermeture.xml'))
    d=mj.MjData(m)
    mj.mj_forward(m,d)
    corps=d.body('body_down_3dprint')
    initial=corps.xmat.reshape(3,3).copy()
    origine=corps.xpos.copy()*1000
    v=MouvementVocal(m,d)
    ctrl=ControleAntennes(m)
    poses,tiges,joints,charges_trace=[],[],[],[]
    neutre=d.site('head').xpos.copy()
    photos=[]
    def verifier_verticale():
        angles=[]
        for i in range(2):
            g=m.geom(f'pollen_antenna_{i}').id
            j=m.geom_dataid[g]
            rotation=np.empty(9)
            mj.mju_quat2Mat(rotation,m.mesh_quat[j])
            # L’axe de la tige est -Y dans le STL d'origine. Annuler le
            # changement de repère effectué par MuJoCo au chargement du mesh.
            axe=-d.geom_xmat[g].reshape(3,3)@rotation.reshape(3,3).T[:,1]
            angles.append(np.degrees(np.arccos(np.clip(axe[2],-1.,1.))))
        print('Inclinaison des antennes au neutre (°)',np.round(angles,3))
        assert max(angles)<1.,angles

    def photo():
        if image:
            cam=mj.MjvCamera()
            cam.lookat[:]=[0,0,.191]
            cam.azimuth,cam.elevation,cam.distance=150,-6,.76
            with mj.Renderer(m,height=400,width=380) as r:
                r.update_scene(d,camera=cam)
                photos.append(Image.fromarray(r.render().copy()))
    def relever():
        torse=initial@corps.xmat.reshape(3,3).T
        p=origine+torse@(d.site('head').xpos*1000-corps.xpos*1000)
        rot=torse@d.site('head').xmat.reshape(3,3)@v.robot.rotation.T
        poses.append(np.r_[p,rot.flatten()])
        tiges.append((d.site_xpos[v.robot.bas+v.robot.haut]*1000-corps.xpos*1000)@torse.T+origine)
        joints.append(d.qpos.copy())
        charges_trace.append(v.charges_appuis(d))
    def transition(ordre,cible):
        for i in range(250):
            v.appliquer(d,ordre if i==0 else None)
            for _ in range(round(.02/m.opt.timestep)):
                mj.mj_step(m,d)
                mj.mj_forward(m,d)
                relever()
            if v.etat==cible:
                return
        raise AssertionError((ordre,v.etat,v.charges_appuis(d)))
    verifier_verticale()
    photo()
    transition('DODO','endormi')
    minima=np.full(4,np.inf)
    jeu=np.inf
    for _ in range(120):
        mj.mj_step(m,d,nstep=round(1/m.opt.timestep))
        mj.mj_forward(m,d)
        relever()
        charges=v.charges_appuis(d)
        minima=np.minimum(minima,charges)
        assert min(charges)>.02 and np.max(np.abs(d.actuator_force))==0
        jeu1,bas,haut=ctrl.mesurer(d)
        jeu=min(jeu,jeu1)
        assert min(bas[:2])>=-77.5 and max(haut[:2])<=77.5 and jeu>3
    ext=bornes(m,d)
    assert np.max(abs(ext[:,:2]))<=77.501
    photo()
    depart_reveil=len(poses)-1
    transition('REVEIL','éveillé')
    trajet=np.asarray(poses[depart_reveil:])
    delta=trajet[:,:3]-trajet[0,:3]
    sortie=np.flatnonzero(delta[:,2]>=9.)[0]
    lateral=np.max(np.linalg.norm(delta[:sortie+1,:2],axis=1))
    rotations=trajet[:sortie+1,3:].reshape(-1,3,3)@trajet[0,3:].reshape(3,3).T
    bascule=np.degrees(np.arccos(np.clip((np.trace(rotations,axis1=1,axis2=2)-1)/2,-1.,1.))).max()
    assert lateral<.5 and bascule<.6, (lateral,bascule)
    print('Levée de 9 mm : écart latéral maximal (mm), rotation (°)',round(lateral,3),round(bascule,3))
    for _ in range(30):
        v.avancer(m,d)
        relever()
    verifier_verticale()
    photo()
    erreur=np.linalg.norm(d.site('head').xpos-neutre)*1000
    assert v.contacts_porteurs(d)==0 and not m.opt.disableactuator and erreur<1 and not np.any(d.warning.number)
    if trace:
        np.savez_compressed(trace,pose=poses,tiges=tiges,qpos=joints,charges=charges_trace,
                            depart_reveil=depart_reveil)
    if image:
        planche=Image.new('RGB',(1140,438),'#182737')
        dess=ImageDraw.Draw(planche)
        for i,(p,titre) in enumerate(zip(photos,('1   Avant le dodo','2   Tête posée sur le corps','3   Retour au neutre'))):
            planche.paste(p,(380*i,0))
            dess.text((380*i+10,410),titre,font=ImageFont.load_default(size=17),fill='white')
        planche.save(image)
    print('Dimensions XYZ au repos, en mm', np.round(ext[1]-ext[0],3))
    print('Charges minimales en N',minima.round(3),'jeu des antennes en mm',round(jeu,2))
    print('Retour au neutre, écart en mm',round(erreur,3),'servos actifs',m.nu)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trace',type=Path)
    parser.add_argument('--image',type=Path)
    args=parser.parse_args()
    verifier(args.trace,args.image)
