"""Maquette d'étude dynamique du dodo coque contre coque, sans les piliers hauts."""
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

from gestes import HERE


def texte(vecteur):
    return " ".join(map(str, vecteur))


def modele_essai(depot, data_diy, decalage):
    xml = ET.parse(HERE/'reachy_105.xml')
    assets = xml.find('asset')
    for el in assets.findall('*[@file]'):
        chemin = HERE/el.get('file')
        if el.get('name') == 'pollen_body_top':
            chemin = HERE.parent/'corps-interieur/corps-haut-reserves.stl'
        if el.get('name') == 'pollen_head_back':
            chemin = HERE.parent/'toit-flex/pollen_head_back.stl'
        el.set('file', str(chemin.resolve()))
    tete = xml.find(".//body[@name='xl_330']")
    corps = xml.find(".//body[@name='body_down_3dprint']")
    for parent, prefixe in [(tete, 'bossage_'), (corps, 'assise_')]:
        for g in parent.findall('geom'):
            if g.get('name', '').startswith(prefixe):
                parent.remove(g)
    # Les rotules restent sur le plateau. Décaler l'habillage, son optique et les antennes.
    t = -data_diy.body('xl_330').xmat.reshape(3, 3).T @ decalage
    dossier = depot/'src/reachy_mini/descriptions/reachy_mini/mjcf'
    source = ET.parse(dossier/'reachy_mini.xml')
    for g in source.findall(".//geom[@class='collision']"):
        nom = g.get('mesh', '')
        est_tete = nom == 'head_one_3dprint_collider_0'
        if not (est_tete or nom.startswith('body_top_3dprint_collider_')):
            continue
        fichier = source.find(f"asset/mesh[@file='collision/coarse/{nom}.stl']").get('file')
        ET.SubElement(assets, 'mesh', name=nom, file=str((dossier/'assets'/fichier).resolve()))
        ET.SubElement(tete if est_tete else corps, 'geom', name=nom, mesh=nom,
                      type='mesh', group='3', contype='2' if est_tete else '4',
                      conaffinity='4' if est_tete else '2', mass='0',
                      pos=g.get('pos'), quat=g.get('quat'))
    for el in tete:
        if el.tag == 'geom' and el.get('name') == 'pollen_neck_reference':
            continue
        if el.tag == 'site' and el.get('name','').startswith('closing_'):
            continue
        if el.tag in ('body', 'geom', 'site'):
            el.set('pos', texte(np.fromstring(el.get('pos','0 0 0'), sep=' ') + t))
    return mj.MjModel.from_xml_string(ET.tostring(xml.getroot(), encoding='unicode'))


def jouer_essai(depot, robot, data_initiale, position, rotation, decalage_mm, antennes):
    decalage = np.asarray(decalage_mm)/1000
    m = modele_essai(depot, data_initiale, decalage)
    d = mj.MjData(m)
    rotvec = Rotation.from_matrix(rotation).as_rotvec()
    depart = robot.angles(0.)
    neutre = robot.angles_plateau(np.eye(3), decalage)
    for u in np.linspace(0, 1, 100):
        d.ctrl[robot.ctrl] = depart + u*(neutre-depart)
        mj.mj_step(m, d, nstep=10)
    for u in np.linspace(0, 1, 151):
        rot = Rotation.from_rotvec(u*rotvec).as_matrix()
        translation = u*(position-robot.origine) + rot@decalage
        d.ctrl[robot.ctrl] = robot.angles_plateau(rot, translation)
        d.ctrl[[m.actuator(n+'_antenna').id for n in ('right', 'left')]] = antennes(u)
        mj.mj_step(m, d, nstep=10)
    mj.mj_step(m, d, nstep=1000)
    # Essai de dépose libre, uniquement dans le modèle numérique.
    m.opt.disableactuator |= 1
    mj.mj_step(m, d, nstep=6000)
    mj.mj_forward(m, d)
    if np.any(d.warning.number) or not np.isfinite(d.qpos).all():
        raise RuntimeError("La maquette numérique est instable.")
    return m, d
