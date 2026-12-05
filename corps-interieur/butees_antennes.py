"""Ajouter les deux butées de parking à la coque arrière à quatre bossages (mm)."""
from pathlib import Path
import struct

import manifold3d as md
import numpy as np


ICI = Path(__file__).resolve().parent
FACETTE = np.dtype([('normale', '<f4', 3), ('sommets', '<f4', (3, 3)), ('attribut', '<u2')])


def lire(chemin):
    points = np.frombuffer(chemin.read_bytes(), FACETTE, offset=84)['sommets'].reshape(-1, 3)
    sommets, indices = np.unique(points, axis=0, return_inverse=True)
    mesh = md.Mesh(sommets, indices.reshape(-1, 3).astype('uint32'))
    mesh.merge()
    solide = md.Manifold(mesh)
    assert solide.status() == md.Error.NoError
    return solide


def butee(coque, y):
    # Appui arrondi Ø3,8 et embase évasée Ø5,6 sur la face arrière.
    def fut(x, longueur, r1, r2):
        return md.Manifold.cylinder(longueur, r1, r2, 64).rotate([0, 90, 0]).translate([x, y, 254])

    bout = md.Manifold.sphere(1.9, 64).translate([-54, y, 254])
    brut = bout + fut(-54, 8, 1.9, 1.9) + fut(-46, 5, 1.9, 2.8) + fut(-41, 10, 2.8, 2.8)
    # Retenir seulement la partie extérieure. La paroi découpe l'embase à sa
    # courbure réelle, sans ajouter de matière dans le logement électronique.
    morceaux = (brut - coque).decompose()
    exterieur, = [p for p in morceaux if p.bounding_box()[0] < -55]
    assert exterieur.bounding_box()[3] < -33
    return exterieur + exterieur.translate([.4, 0, 0])


def exporter(piece, fichier):
    piece, = [p for p in piece.decompose() if abs(p.volume()) > 1e-6]
    piece = piece.simplify(.00005)
    assert piece.status() == md.Error.NoError
    mesh = piece.to_mesh()
    faces = np.zeros(len(mesh.tri_verts), dtype=FACETTE)
    faces['sommets'] = mesh.vert_properties[mesh.tri_verts, :3]
    a, b, c = faces['sommets'].transpose(1, 0, 2)
    normales = np.cross(b - a, c - a)
    faces['normale'] = normales / np.maximum(np.linalg.norm(normales, axis=1)[:, None], 1e-20)
    fichier.write_bytes(bytes(80) + struct.pack('<I', len(faces)) + faces.tobytes())
    copie = lire(fichier)
    assert len(copie.decompose()) == 1 and abs(copie.volume() - piece.volume()) < .15


def produire():
    coque = lire(ICI / 'tete-arriere-dodo.stl')
    piece = coque + butee(coque, -45.3135) + butee(coque, 42.9286)
    exporter(piece, ICI / 'tete-arriere-dodo-butees.stl')


def verifier_courses():
    """Comparer les limites du modèle à la première touche des maillages imprimables."""
    import mujoco as mj

    simulation = ICI.parent / 'simulation'
    modele = mj.MjModel.from_xml_path(str(simulation / 'reachy_105.xml'))
    data = mj.MjData(modele)
    coque = lire(ICI / 'tete-arriere-dodo.stl')
    for i, (cote, y, sens) in enumerate([('right', -45.3135, -1), ('left', 42.9286, 1)]):
        joint = modele.joint(cote + '_antenna')
        limite = (44.5, 51.5)[i]  # Montage précédent avec les porte-antennes d'origine.
        fixe = butee(coque, y)
        noms = [f'pollen_antenna_{i}', f'pollen_antenna_body_{i}', 'antenna_interface_' + cote]
        mobile = md.Manifold.batch_boolean([lire(simulation / 'maillages' / (n + '.stl')) for n in noms],
                                           md.OpType.Add)
        corps = joint.bodyid.item()
        def distance(angle):
            data.joint(joint.name).qpos[0] = np.radians(sens * angle)
            mj.mj_kinematics(modele, data)
            repere = np.column_stack([data.xmat[corps].reshape(3, 3), 1000 * data.xpos[corps]])
            return fixe.min_gap(mobile.transform(repere), 5.)

        assert all(distance(a) > .001 for a in np.arange(-90, limite, 1.))
        assert distance(limite - .05) > .001 and distance(limite + .05) < .0001, cote


if __name__ == '__main__':
    produire()
    verifier_courses()
