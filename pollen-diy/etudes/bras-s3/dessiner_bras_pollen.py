"""Vues orthographiques à échelle commune, à partir des deux STL et du repère MJCF."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation


def triangles(path):
    format_stl = [('normale', '<f4', 3), ('sommets', '<f4', (3, 3)), ('attribut', '<u2')]
    return np.fromfile(path, dtype=format_stl, offset=84)['sommets'].astype(float)


def dessiner(stl, sortie, titre_diy='Reachy DIY  ·  S1 sur MG90S'):
    pollen = Path(__file__).resolve().parents[2]
    robot = ET.parse(pollen / 'reachy_pollen_reference.xml')
    geom = robot.find(".//body[@name='dc15_a01_horn_dummy']/geom[@mesh='mp01062_stewart_arm_3']")
    ref = triangles(pollen / 'maillages-pollen/mp01062_stewart_arm_3.stl')
    rotation = Rotation.from_quat(np.roll(np.fromstring(geom.get('quat'), sep=' '), -1))
    ref = 1000 * (rotation.apply(ref.reshape(-1, 3)).reshape(-1, 3, 3) +
                  np.fromstring(geom.get('pos'), sep=' '))
    image = Image.new('RGB', (1400, 610), '#faf9f5')
    dessin = ImageDraw.Draw(image)

    def texte(x, y, contenu, taille, gras=False):
        try:
            police = ImageFont.truetype('segoeuib.ttf' if gras else 'segoeui.ttf', taille)
        except OSError:
            police = ImageFont.load_default(size=taille)
        dessin.text((x, y), contenu, font=police, fill='#163646')

    def projeter(t, x, y, couleur):
        normales = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        normales /= np.maximum(np.linalg.norm(normales, axis=1)[:, None], 1e-12)
        lumiere = .75 + normales @ [-.12, .16, .21]
        points = t[:, :, :2] * [10, -10] + [x, y]
        for i in np.argsort(t[:, :, 2].mean(1)):
            dessin.polygon(list(map(tuple, points[i])), fill=tuple(np.clip(couleur*lumiere[i], 0, 255).astype(int)))

    for j, (titre, t, couleur) in enumerate((
            ('Pollen  ·  MP01062', ref, np.array([109, 132, 142])),
            (titre_diy, triangles(stl), np.array([56, 141, 137])))):
        x = 45 + 690*j
        texte(x, 18, titre, 31, True)
        texte(x, 78, 'Vue de dessus', 20)
        projeter(t, x+115, 212, couleur)
        texte(x, 322, 'Profil', 20)
        projeter(t[:, :, [0, 2, 1]] * [1, 1, -1], x+115, 415, couleur)
        for dx in (0, 400):
            dessin.line((x+115+dx, 486, x+115+dx, 506), fill='#536b73', width=2)
        dessin.line((x+115, 496, x+515, 496), fill='#536b73', width=2)
        texte(x+199, 508, '40 mm entre les axes', 21)
    texte(45, 566, 'Même échelle dans les quatre vues. Géométries seules, sans visserie.', 21)
    image.save(sortie)


if __name__ == '__main__':
    dessiner(*sys.argv[1:])
