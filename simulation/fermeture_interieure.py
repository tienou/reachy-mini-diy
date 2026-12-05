"""Fermeture sur quatre portées intérieures. Cotes CAO en mm, repère Pollen."""
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

from gestes import HERE, Plateforme

ORIGINE = np.array([0., 0., 172.1316])
ATTACHES = np.array([-12., 0., 34.])
REPOS = np.array([-12., 0., 137.])
NEUTRE = ORIGINE - [0,0,5.]
HENGE = np.array([-18.,0.,131.5])
PITCH = 19.
RAYON = 2.5
BOSSES = np.array([(x, y, z) for x,z in [(-15,182.9),(28,184.3)] for y in (-52,52)])
ROT = Rotation.from_euler('y', PITCH, degrees=True).as_matrix()
SIEGES = (BOSSES-ORIGINE)@ROT.T+REPOS-[0,0,RAYON]


def produire():
    xml = ET.parse(HERE/'reachy_105.xml')
    m = mj.MjModel.from_xml_path(str(HERE/'reachy_105.xml'))
    d = mj.MjData(m)
    mj.mj_forward(m, d)
    tete = xml.find(".//body[@name='xl_330']")
    corps = xml.find(".//body[@name='body_down_3dprint']")
    def coord(parent, monde):
        b = d.body(parent.attrib['name'])
        return b.xmat.reshape(3,3).T@(monde/1000-b.xpos)
    t = -d.body('xl_330').xmat.reshape(3,3).T @ ATTACHES / 1000
    for el in tete:
        if el.tag == 'geom' and el.get('name') == 'pollen_neck_reference':
            continue
        if el.tag == 'site' and el.get('name','').startswith('closing_'):
            continue
        if el.tag in ('body','geom','site','inertial'):
            p = np.fromstring(el.get('pos','0 0 0'), sep=' ') + (0.9*t if el.tag == 'inertial' else t)
            el.set('pos',' '.join(map(str,p)))
    for i, (bosse, siege) in enumerate(zip(BOSSES,SIEGES)):
        for parent,nom,p in [(tete,'bossage_',coord(tete,bosse)+t),
                             (corps,'assise_',coord(corps,siege-[0,0,1]))]:
            parent.find(f"geom[@name='{nom}{i}']").set('pos',' '.join(map(str,p)))
    noms = {'pollen_body_top': '../corps-interieur/corps-fermeture.stl',
            'pollen_head_back': '../corps-interieur/tete-fermeture.stl',
            'pollen_head_front': '../corps-interieur/facade-fermeture.stl',
            'camera_holder': '../corps-interieur/camera-fermeture.stl',
            'berceau': '../corps-interieur/berceau-fermeture.stl',
            'pollen_neck_reference': '../corps-interieur/cou-fermeture.stl'}
    assets=xml.find('asset')
    repere=corps.find("geom[@name='berceau']")
    commun=dict(group='2',contype='0',conaffinity='0',mass='0',quat=repere.get('quat'))
    for nom,fichier in [('selle_henge','selle-fermeture'),('platine_servo','platine-servo-fermeture')]:
        ET.SubElement(assets,'mesh',name=nom,file=f'../corps-interieur/{fichier}.stl',scale='.001 .001 .001')
        ET.SubElement(corps,'geom',name=nom,mesh=nom,type='mesh',pos=repere.get('pos'),
                      rgba='.33 .35 .35 1',**commun)
    for nom,dimensions in [('henge_corps',[64,38,19]),('henge_embouts',[70,16,20])]:
        ET.SubElement(corps,'geom',name=nom,type='box',size=' '.join(map(str,np.array(dimensions)/2000)),
                      pos=' '.join(map(str,coord(corps,HENGE))),rgba='.12 .14 .15 1',**commun)
    custom=ET.SubElement(xml.getroot(),'custom')
    for nom,p in [('neutre_coque_mm',NEUTRE),('repos_coque_mm',REPOS),('tangage_coque_deg',[PITCH])]:
        ET.SubElement(custom,'numeric',name=nom,data=' '.join(map(str,p)))
    for el in xml.findall('asset/*[@file]'):
        chemin = noms.get(el.get('name'),el.get('file'))
        el.set('file',chemin)
    path=HERE/'reachy_fermeture.xml'
    xml.write(path,encoding='utf-8',xml_declaration=True)
    m=mj.MjModel.from_xml_path(str(path))
    d=mj.MjData(m)
    mj.mj_forward(m,d)
    robot=Plateforme(m,d)
    neutre=robot.angles(0)
    for u in np.linspace(0,1,100):
        d.ctrl[robot.ctrl]=u*neutre
        mj.mj_step(m,d,nstep=10)
    mj.mj_step(m,d,nstep=1500)
    ET.SubElement(ET.SubElement(xml.getroot(),'keyframe'),'key',name='eveil',
                  qpos=' '.join(map(str,d.qpos)),ctrl=' '.join(map(str,d.ctrl)))
    ET.indent(xml)
    xml.write(path,encoding='utf-8',xml_declaration=True)


if __name__ == "__main__":
    produire()
