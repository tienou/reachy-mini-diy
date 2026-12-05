"""Contrôle volumique des deux implantations internes évaluées pour le dodo."""
import sys
import xml.etree.ElementTree as ET

import manifold3d as md
import numpy as np
from scipy.spatial.transform import Rotation

from gestes import HERE


def verifier_volumes(modele, data, robot, position, rotation, decalage_tete):
    pieces = HERE.parent/'corps-interieur'
    sys.path.insert(0, str(pieces))
    from butees_antennes import lire

    xml = ET.parse(HERE/'reachy_105.xml')
    def solide(nom):
        g = xml.find(f".//geom[@name='{nom}']")
        chemin = xml.find(f"asset/mesh[@name='{g.get('mesh')}']").get('file')
        body = modele.geom_bodyid[modele.geom(nom).id]
        orientation = data.xmat[body].reshape(3, 3)
        pos = np.fromstring(g.get('pos','0 0 0'), sep=' ')*1000
        quat = np.fromstring(g.get('quat','1 0 0 0'), sep=' ')
        rot = Rotation.from_quat(np.roll(quat, -1)).as_matrix()
        return lire(HERE/chemin).transform(np.c_[orientation@rot, 1000*data.xpos[body]+orientation@pos])

    platine = md.Manifold.batch_boolean([solide('stewart_plate')] +
            [solide(f'mg90s_stewart_{i}') for i in range(1,7)], md.OpType.Add)
    roulement = solide('bearing_adapter')
    print("Platine / support du roulement avant puis après déplacement (mm³)",
          [round((platine.translate(v)^roulement).volume(), 1) for v in ([0,0,0], [7,0,-18])])

    cou = lire(pieces/'cou-passage-deporte.stl').translate(decalage_tete)
    # Deux enveloppes du Henge sur chant. Cotes du contrôle d'implantation du montage.
    centre = [8.85,-5.96,141.]
    orientation = Rotation.from_euler('ZYX',[11.71,0,90],degrees=True).as_matrix()
    henge = (md.Manifold.cube([64,38,19],center=True) + md.Manifold.cube([70,16,20],center=True)).transform(
        np.c_[orientation, centre])
    fin = cou.transform(np.c_[rotation, 1000*(position-rotation@robot.origine)])
    for nom, fixe in [('Henge',henge), ('selle',lire(pieces/'selle-henge.stl'))]:
        print(f"Cou déplacé / {nom} en pose cible (mm³)", round((fin^fixe).volume(),1))
    for nom in ('pollen_head_back', 'pollen_head_front', 'camera_holder', 'ov4689_camera',
                'mg90s_antenna_left', 'mg90s_antenna_right'):
        print(f"Cou déplacé / {nom} dans la tête (mm³)", round((cou^solide(nom)).volume(),1))
