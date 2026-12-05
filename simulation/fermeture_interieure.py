"""Fermeture directe de la tête sur le chant du corps. Cotes CAO en mm, repère Pollen."""
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

from gestes import HERE, Plateforme
from repli_antennes import SUPPORTS_VERTICAUX, LOGEMENTS, DECALAGE_LOGEMENT, EVEIL_ANTENNES, configurer

ORIGINE = np.array([0., 0., 172.1316])
ATTACHES = np.array([-12., 0., 34.])
REPOS = np.array([-12., 0., 135.])
NEUTRE = ORIGINE - [0,0,5.]
HENGE = np.array([-18.,0.,131.5])
PITCH = 19.
ROT = Rotation.from_euler('y', PITCH, degrees=True).as_matrix()


def produire():
    xml = ET.parse(HERE/'reachy_105.xml')
    configurer(xml.getroot(),SUPPORTS_VERTICAUX)
    m = mj.MjModel.from_xml_path(str(HERE/'reachy_105.xml'))
    d = mj.MjData(m)
    mj.mj_forward(m, d)
    tete = xml.find(".//body[@name='xl_330']")
    corps = xml.find(".//body[@name='body_down_3dprint']")
    # Les STL au neutre sont dans le repère monde du modèle de référence.
    parent=d.body('xl_330')
    parent_rot=parent.xmat.reshape(3,3)
    for cote,(pivot,rotvec) in LOGEMENTS.items():
        tete.remove(tete.find(f"geom[@name='antenna_holder_{cote}']"))
        pivot_local=parent_rot.T@(np.array(pivot)/1000-parent.xpos)
        rotation=parent_rot.T@Rotation.from_rotvec(rotvec).as_matrix()@parent_rot
        rotor=tete.find(f"body/joint[@name='{cote}_antenna']/..")
        for el in (rotor,tete.find(f"geom[@name='mg90s_antenna_{cote}']")):
            p=np.fromstring(el.get('pos','0 0 0'),sep=' ')
            q=np.fromstring(el.get('quat','1 0 0 0'),sep=' ')
            p=pivot_local+rotation@(p-pivot_local)+parent_rot.T@DECALAGE_LOGEMENT/1000
            q=Rotation.from_matrix(rotation@Rotation.from_quat(np.roll(q,-1)).as_matrix()).as_quat()
            el.set('pos',' '.join(map(str,p)))
            el.set('quat',' '.join(map(str,np.roll(q,1))))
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
    # Les deux maillages portent directement l'un sur l'autre. Les petites
    # primitives invisibles échantillonnent la normale du chant imprimable.
    import sys
    sys.path.insert(0,str(HERE.parent/'corps-interieur'))
    from fermeture import contact_chant
    enveloppe, contacts=contact_chant()
    for parent,prefixe in [(tete,'bossage_'),(corps,'assise_')]:
        for g in list(parent.findall('geom')):
            if g.get('name','').startswith(prefixe):
                parent.remove(g)
    sommets=enveloppe.to_mesh().vert_properties[:,:3]
    coords=np.array([coord(tete,p)+t for p in sommets])
    ET.SubElement(xml.find('asset'),'mesh',name='peau_portante',
                  vertex=' '.join(f'{v:.9g}' for v in coords.flat))
    xml.find('option').set('impratio','10')
    commun=dict(group='3',mass='0',condim='6',friction='.55 .002 .001',
                solref='.004 1',solimp='.99 .999 .0001')
    ET.SubElement(tete,'geom',name='peau_portante',type='mesh',mesh='peau_portante',
                  contype='4',conaffinity='2',**commun)
    for angle,point,normale in contacts:
        rayon=1.2
        pos=coord(corps,point+rayon*normale)
        ET.SubElement(corps,'geom',name=f'chant_{angle}',type='sphere',size=str(rayon/1000),
                      pos=' '.join(map(str,pos)),contype='2',conaffinity='4',**commun)
    noms = {'pollen_body_top': '../corps-interieur/corps-fermeture.stl',
            'pollen_head_back': '../corps-interieur/tete-fermeture.stl',
            'pollen_head_front': '../corps-interieur/facade-fermeture.stl',
            'camera_holder': '../corps-interieur/camera-fermeture.stl',
            'berceau': '../corps-interieur/berceau-fermeture.stl',
            'pollen_neck_reference': '../corps-interieur/cou-fermeture.stl'}
    assets=xml.find('asset')
    # La gorge et la patte de la tête sont dans le même repère d'assemblage.
    ET.SubElement(assets,'mesh',name='cale_usb',file='../corps-interieur/cale-usb-fermeture.stl',scale='.001 .001 .001')
    fixation=dict(tete.find("geom[@name='pollen_head_back']").attrib)
    fixation.update(name='cale_usb',mesh='cale_usb',mass='0')
    ET.SubElement(tete,'geom',**fixation)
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
    # Assembler les six biellettes à vide avant de charger la pose initiale.
    # Les contacts et la pesanteur sont rétablis avant de sauvegarder le neutre.
    gravite = m.opt.gravity.copy()
    m.opt.gravity[:] = 0.
    m.opt.disableflags |= mj.mjtDisableBit.mjDSBL_CONTACT.value
    for u in np.linspace(0,1,100):
        d.ctrl[robot.ctrl]=u*neutre
        d.ctrl[[m.actuator(s+'_antenna').id for s in SUPPORTS_VERTICAUX]]=np.radians(EVEIL_ANTENNES)*u
        mj.mj_step(m,d,nstep=10)
    m.opt.disableflags &= ~mj.mjtDisableBit.mjDSBL_CONTACT.value
    for u in np.linspace(0,1,50):
        m.opt.gravity[:] = gravite * u
        mj.mj_step(m,d,nstep=10)
    mj.mj_step(m,d,nstep=1500)
    assert np.linalg.norm(d.site('head').xpos - NEUTRE/1000) < .008
    assert not d.ncon and not np.any(d.warning.number)
    ET.SubElement(ET.SubElement(xml.getroot(),'keyframe'),'key',name='eveil',
                  qpos=' '.join(map(str,d.qpos)),ctrl=' '.join(map(str,d.ctrl)))
    ET.indent(xml)
    xml.write(path,encoding='utf-8',xml_declaration=True)


if __name__ == "__main__":
    produire()
