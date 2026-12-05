"""Cotes des porte-antennes dans le repère du palonnier (mm, degrés)."""
from dataclasses import dataclass
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np


@dataclass(frozen=True)
class Support:
    origine: tuple
    transverse: tuple
    tige: tuple
    talon: tuple
    butee: float
    fichier: str

    def axes(self):
        y = np.array(self.tige) / np.linalg.norm(self.tige)
        x = self.transverse - np.dot(self.transverse, y) * y
        x /= np.linalg.norm(x)
        return np.column_stack([x, y, np.cross(x, y)])


SUPPORTS = {
    'right': Support((3.39577, 9.04019, -26.60393), (.3897683, .2307083, .8915460),
                     (.0945104, -.9730204, .2104734), (8.47473, -11.87533, -10.86063),
                     -76., 'porte-antenne-droit'),
    'left': Support((15.94365, 13.30546, -28.69273), (-.4025277, .2687191, .8750780),
                    (-.1051446, -.9631888, .2474106), (-7.38710, -15.83084, -10.79182),
                    73., 'porte-antenne-gauche'),
}
BASE_TIGE = np.array([0., -4., -10.3])
SUPPORTS_DOS = {
    'right': Support((-14.90,-7.53,-41.92), (.53262085,.32967575,.77950557),
                     (-.7117409,-.3629029,.6014369), SUPPORTS['right'].talon,
                     -76., 'porte-antenne-dos-droit'),
    'left': Support((-6.0952,-3.1607,-27.3659), (-.548299,.2986298,.7811456),
                    (.7089126,-.503137,.4942632), SUPPORTS['left'].talon,
                    73., 'porte-antenne-dos-gauche'),
}
# Cotes dans le repère du palonnier. La base et la direction des tiges
# au parking sont les mêmes que dans la bêta 7, avec les nouveaux axes.
SUPPORTS_VERTICAUX = {
    'right': Support((7.765908,-5.677348,-36.553482), (.173809,.318149,.931972),
                     (-.892384,-.368706,.260204), (16.709835,-10.486256,1.219854),
                     -76., 'porte-antenne-dos-droit'),
    'left': Support((-20.384025,-1.571915,-15.860333), (-.236422,.270757,.933164),
                    (.834654,-.514375,.196905), (-15.829889,-14.764518,-.300234),
                    73., 'porte-antenne-dos-gauche'),
}
EVEIL_ANTENNES = (62.77,-53.92)
# Pivot (mm) et rotation axe-angle (rad) dans le repère des STL.
LOGEMENTS = {
    'right': ((-36.75686,-52.19248,244.15092),(.18280071,-.34516850,-.13580469)),
    'left': ((-36.75687,52.19257,244.15090),(-.14888154,-.29045223,.15499390)),
}
DECALAGE_LOGEMENT = np.array([-7.,0.,-6.])
VIS_X = (-5.3, 5.3)
VIS_Y = 9.7


def texte(valeurs):
    return ' '.join(f'{v:.10g}' for v in valeurs)


def placer(geom, axes, origine):
    quat = np.empty(4)
    mj.mju_mat2Quat(quat, axes.flatten())
    geom.set('quat', texte(quat))
    geom.set('pos', texte(origine / 1000))


def configurer(racine, supports=SUPPORTS):
    assets = racine.find('asset')
    if assets.find("mesh[@name='bride_antenne']") is None:
        ET.SubElement(assets, 'mesh', name='bride_antenne', file='../corps-interieur/bride-antenne.stl',
                      scale='.001 .001 .001')
    for i, (cote, s) in enumerate(supports.items()):
        nom = cote + '_antenna'
        corps = next(b for b in racine.iter('body') if b.find(f"joint[@name='{nom}']") is not None)
        joint = corps.find(f"joint[@name='{nom}']")
        limites = [s.butee, 90.] if i == 0 else [-90., s.butee]
        joint.set('range', texte(np.radians(limites)))
        # La limite unilatérale représente le contact du talon contre le pion de coque.
        inertie = corps.find('inertial')
        if inertie is not None:
            corps.remove(inertie)
        rotor = f'pollen_antenna_body_{i}'
        assets.find(f"mesh[@name='{rotor}']").set('file', f'../corps-interieur/{s.fichier}.stl')
        axes, base = s.axes(), np.array(s.origine)
        rotation = axes @ np.diag([1., -1., -1.])
        tige = corps.find(f"geom[@name='pollen_antenna_{i}']")
        placer(tige, rotation, base - rotation @ BASE_TIGE)
        tige.set('mass', '.0053')
        corps.find(f"geom[@name='{rotor}']").set('mass', '.0049' if i == 0 else '.0051')
        corps.find(f"geom[@name='antenna_interface_{cote}']").set('mass', '.0018')
        # Éléments régénérables, y compris les enveloppes des vis M2 et des écrous.
        for g in list(corps.findall('geom')):
            if g.get('name', '').startswith(('bride_', 'vis_bride_', 'ecrou_bride_')):
                corps.remove(g)
        def ajouter(nom, **attributs):
            return ET.SubElement(corps, 'geom', name=nom, group='2', contype='0', conaffinity='0', **attributs)
        bride = ajouter('bride_' + cote, type='mesh', mesh='bride_antenne', mass='.0009', rgba='.12 .14 .16 1')
        placer(bride, axes, base + .12 * axes[:, 2])
        for k, x in enumerate(VIS_X):
            for label, rayon, bas, haut, masse in [('vis_bride_tige', 1., -7.3, 4.7, .00029),
                    ('vis_bride_tete', 1.95, 4.7, 6.7, .00016), ('ecrou_bride', 2.35, -4.7, -3.1, .00012)]:
                extremites = [base + axes @ [x, VIS_Y, z] for z in (bas, haut)]
                ajouter(f'{label}_{cote}_{k}', type='cylinder', size=str(rayon / 1000),
                        fromto=texte(np.ravel(extremites) / 1000), mass=str(masse), rgba='.4 .43 .46 1')
