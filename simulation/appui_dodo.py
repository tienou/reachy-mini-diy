"""Cotes communes aux STL et aux contacts MuJoCo, en mm au neutre."""
import math
import xml.etree.ElementTree as ET

import numpy as np
import mujoco as mj
from repli_antennes import configurer

TANGAGE = 8.
DESCENTE = .95  # Géométrie au repos, en mm.
RAYON = 2.5
DEMI_PLAGE = 3.5
Z_PIVOT = 172.1316
# Centres des quatre bossages, 0,7 mm sous la peau Varshil à ces coordonnées.
BOSSAGES = [(x, y, z) for x, z in [(-1., 181.33), (12., 180.60)] for y in (-52., 52.)]


def assise(point):
    x, y, z = point
    c, s = math.cos(math.radians(TANGAGE)), math.sin(math.radians(TANGAGE))
    return np.array([c*x + s*(z-Z_PIVOT), y,
                     Z_PIVOT - s*x + c*(z-Z_PIVOT) - DESCENTE - RAYON])


def ajouter_contacts(racine):
    """Les petites sphères et tables représentent uniquement les surfaces portantes."""
    configurer(racine)
    for fixe, parent in [(True, 'pollen_body_top'), (False, 'pollen_head_back')]:
        element = racine.find(".//body[@name='%s']" % ('body_down_3dprint' if fixe else 'xl_330'))
        for ancien in element.findall('geom'):
            if (ancien.get('name') or '').startswith(('assise_', 'bossage_')):
                element.remove(ancien)
        repere = element.find("geom[@name='%s']" % ('berceau' if fixe else parent))
        geom = element.find(f"geom[@name='{parent}']")
        geom.attrib.update({k: repere.get(k) for k in ('pos', 'quat')})
        fichier = 'corps-haut-reserves-dodo' if fixe else 'tete-arriere-dodo-butees'
        racine.find(f"asset/mesh[@name='{parent}']").set('file', f'../corps-interieur/{fichier}.stl')
        origine = np.fromstring(repere.get('pos'), sep=' ')
        quat = np.fromstring(repere.get('quat'), sep=' ')
        rot = np.empty(9)
        mj.mju_quat2Mat(rot, quat / np.linalg.norm(quat))
        for i, point in enumerate(BOSSAGES):
            position = assise(point) - [0, 0, 1] if fixe else np.array(point)
            centre = origine + rot.reshape(3, 3) @ (position/1000)
            ET.SubElement(element, 'geom', name=('assise_' if fixe else 'bossage_')+str(i),
                          type='box' if fixe else 'sphere',
                          size=f'{DEMI_PLAGE/1000} {DEMI_PLAGE/1000} .001' if fixe else str(RAYON/1000),
                          pos=' '.join(map(str, centre)), quat=' '.join(map(str, quat)),
                          contype='2' if fixe else '4', conaffinity='4' if fixe else '2',
                          mass='0', group='3', rgba='.3 .3 .3 0',
                          friction='.4 .002 .0001', solref='.004 1')
