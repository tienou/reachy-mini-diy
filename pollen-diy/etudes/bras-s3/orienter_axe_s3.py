"""Incliner le MG90S S3 autour du centre de la rotule en position d'assemblage."""
import argparse
import json
import os
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco as mj
import numpy as np
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation

from bras_communs import bas, corps, rotations, geometrie, inertie
from controle import coins
from jeux_bras_communs import certifier
from poche_dht import lire_stl
from visserie_s3 import REFERENCE


def direction_cycle():
    m = mj.MjModel.from_xml_path(str(REFERENCE / 'scene.xml'))
    d = mj.MjData(m)
    normales = []
    with np.load(REFERENCE / 'cycle-essai.npz') as data:
        for phase in ('descente','repos','reveil'):
            for q in data[phase]:
                d.qpos[:] = q
                mj.mj_kinematics(m, d)
                normal = d.body(corps(3)).xmat.reshape(3,3).T @ d.body('stewart_link_rod_3').xmat.reshape(3,3)[:,2]
                normales.append(normal * np.sign(normal[2]))
        q_dodo = data['repos'][-1]
    normales = np.array(normales)
    def axe(x):
        p = np.r_[x,1.]
        return p / np.linalg.norm(p)
    sol = minimize(lambda x: -min(normales @ axe(x)), [0.,0.], method='Nelder-Mead',
                   options={'maxiter':1000,'xatol':1.e-10,'fatol':1.e-12})
    assert sol.success
    return axe(sol.x), q_dodo


def texte(x):
    return ' '.join(format(v,'.15g') for v in x)


def tourner(el, pivot, rotation):
    pos = np.fromstring(el.get('pos','0 0 0'),sep=' ')
    old = rotations(np.fromstring(el.get('quat','1 0 0 0'),sep=' '))
    el.set('pos',texte(pivot + rotation @ (pos-pivot)))
    el.set('quat',texte(np.roll(Rotation.from_matrix(rotation @ old).as_quat(),1)))


def monter(dest, deg, axe_seul):
    direction, q_dodo = direction_cycle()
    m = mj.MjModel.from_xml_path(str(REFERENCE / 'scene.xml'))
    d = mj.MjData(m)
    d.qpos[:] = q_dodo
    mj.mj_kinematics(m,d)
    base = d.body('body_down_3dprint')
    inv = base.xmat.reshape(3,3).T
    r = inv @ d.body(corps(3)).xmat.reshape(3,3)
    normal_rotation = np.cross([0,0,1.],direction)
    rotation = Rotation.from_rotvec(r @ normal_rotation/np.linalg.norm(normal_rotation) * np.radians(deg)).as_matrix()
    # Assembler les six biellettes de 85 mm en position CAO fermée avant le cycle.
    d.qpos[:] = m.qpos0
    mj.mj_kinematics(m,d)
    inv = base.xmat.reshape(3,3).T
    pivot = inv @ (d.body('stewart_link_rod_3').xpos-base.xpos)
    parent = inv @ d.body(corps(3)).xmat.reshape(3,3)
    robot = ET.parse(REFERENCE/'robot.xml')
    for el in robot.findall('./asset/*[@file]'):
        el.set('file',Path(os.path.relpath(REFERENCE/el.get('file'),dest)).as_posix())
    bras = robot.find(f".//body[@name='{corps(3)}']")
    if axe_seul:
        # Étude idéale avant conception d'un siège. Vérifier la pénétration dans le bras.
        rot = Rotation.from_rotvec(normal_rotation/np.linalg.norm(normal_rotation) * np.radians(deg)).as_matrix()
        centre = np.fromstring(bras.find('body').get('pos'),sep=' ')
        for el in bras.findall('geom'):
            if el.get('mesh')=='stewart_link_ball' or el.get('name') in ('S3_vis_m3x14_5','S3_bague','S3_ecrou_m3'):
                tourner(el,centre,rot)
    else:
        for el in (bras, robot.find(".//geom[@name='mg90s_stewart_3']")):
            tourner(el,pivot,rotation)
        rod = bras.find('body')
        old = rotations(np.fromstring(rod.get('quat'),sep=' '))
        rod.set('quat',texte(np.roll(Rotation.from_matrix(parent.T @ rotation.T @ parent @ old).as_quat(),1)))
    dest.mkdir(exist_ok=True)
    robot.write(dest/'robot.xml',encoding='utf-8')
    shutil.copyfile(REFERENCE/'scene.xml',dest/'scene.xml')
    if axe_seul:
        m=mj.MjModel.from_xml_path(str(dest/'scene.xml'))
        composants=[]
        for g in np.flatnonzero(m.geom_bodyid==m.body(corps(3)).id):
            v,f=geometrie(m,g)
            densite={'S3_adaptateur':1240,'S3_palonnier_fourni':1140}.get(m.geom(g).name,7850)
            composants.append((v@rotations(m.geom_quat[g]).T+1000*m.geom_pos[g],f,densite))
        bras.find('inertial').attrib.update(inertie(composants))
        robot.write(dest/'robot.xml',encoding='utf-8')
    poses, repos, bilan = [], [], {}
    bas.verifier(poses,True,str((dest/'scene.xml').resolve()),bilan,repos,pose_video=True)
    i,j = bilan['debut_descente'],bilan['debut_reveil']
    np.savez(dest/'cycle-essai.npz',descente=poses[i:j],repos=repos,reveil=poses[j:])
    (dest/'cycle.json').write_text(json.dumps(bilan,indent=2),encoding='utf8')


def minimum(piece, oeil, rs, ts):
    """Encadrer le minimum à 0,03 mm sur toutes les poses enregistrées."""
    boites=coins(piece.bounding_box()) @ rs.transpose(0,2,1) + ts[:,None,:]
    def mesure(i, plafond):
        mobile=piece.transform(np.c_[rs[i],ts[i]])
        for rayon in (1.3,2.1,3.35,4.6,plafond):
            limite=min(rayon,plafond)
            distance=mobile.min_gap(oeil,limite)
            if distance < limite or limite==plafond:
                return float(distance)
    temoin,indice=min((mesure(i,20),int(i)) for i in np.linspace(0,len(rs)-1,5,dtype=int))
    pile=[(0,len(rs)-1)]
    while pile:
        a,b=pile.pop()
        i=(a+b)//2
        deplacement=np.linalg.norm(boites[a:b+1]-boites[i],axis=2).max()
        plafond=temoin+deplacement+.001
        valeur=mesure(i,plafond)
        if valeur<temoin:
            temoin,indice=valeur,i
        if valeur-deplacement>=temoin-.03:
            continue
        if a<i: pile.append((a,i-1))
        if i<b: pile.append((i+1,b))
    return {'min_borne_mm':float(np.floor(max(0,temoin-.03)*1000)/1000),
            'min_observe_mm':round(temoin,4),'pose':indice}


def jeux(dest):
    m = mj.MjModel.from_xml_path(str(dest/'scene.xml'))
    d = mj.MjData(m)
    rod = lire_stl(Path(__file__).resolve().parents[2]/'maillages-pollen/stewart_link_rod.stl')
    eye = rod.scale([1000]*3).translate([-42.5,0,0])
    arm = lire_stl(REFERENCE/'bras-commun.stl')
    screw = lire_stl(REFERENCE/'vis_bague.stl')
    parts = {'bras':arm,'vis':screw,'tete':screw ^ bas.boite([34,-6,10.85],[46,6,14]),
             'entretoise':lire_stl(REFERENCE/'bague.stl')}
    xml=ET.parse(dest/'robot.xml')
    vis=xml.find(".//geom[@name='S3_vis_m3x14_5']")
    rotation_vis=rotations(np.fromstring(vis.get('quat','1 0 0 0'),sep=' '))
    translation_vis=1000*np.fromstring(vis.get('pos','0 0 0'),sep=' ')
    for k in ('vis','tete','entretoise'):
        parts[k]=parts[k].transform(np.c_[rotation_vis,translation_vis])
    interference={k:round((parts[k]^arm).volume(),4) for k in ('vis','entretoise')}
    angles = {}
    controle = {}
    with np.load(dest/'cycle-essai.npz') as poses:
        for phase in poses:
            rot,trans = [],[]
            for q in poses[phase]:
                d.qpos[:]=q
                mj.mj_kinematics(m,d)
                bras = d.body(corps(3))
                oeil = d.body('stewart_link_rod_3')
                inv = oeil.xmat.reshape(3,3).T
                rot.append(inv @ bras.xmat.reshape(3,3))
                trans.append(1000*inv @ (bras.xpos-oeil.xpos))
            rs,ts=np.array(rot),np.array(trans)
            angles[phase]=np.degrees(np.arccos(np.clip(abs((rs@rotation_vis)[:,2,2]),0,1))).max()
            controle[phase]={}
            for nom,part in parts.items():
                gap=minimum(part,eye,rs,ts)
                if nom=='bras' and gap['min_borne_mm']<3.30<=gap['min_observe_mm']:
                    if certifier(part,eye,rs,ts,3.30) is None:
                        gap['min_borne_mm']=3.30
                controle[phase][nom]=gap
            print(phase,angles[phase],{k:v['min_borne_mm'] for k,v in controle[phase].items()},flush=True)
    (dest/'axe.json').write_text(json.dumps({'inclinaison_relative_max_deg':angles,'jeux':controle,
        'intersections_avec_bras_mm3':interference},indent=2),encoding='utf8')


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('degres',type=float)
    cli.add_argument('--mesure-seule',action='store_true')
    cli.add_argument('--axe-seul',action='store_true')
    args=cli.parse_args()
    dest=REFERENCE.parent/(f'axe-S3-{args.degres:g}deg'+('-rotule' if args.axe_seul else ''))
    if not args.mesure_seule:
        monter(dest,args.degres,args.axe_seul)
    jeux(dest)
