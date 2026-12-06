"""Volumes de contact du dodo dérivés des STL visibles, dans leurs repères de corps."""
import xml.etree.ElementTree as ET

import numpy as np
from scipy.spatial import ConvexHull

from construire import ICI, quaternion, texte
from verifier import geometrie, mj, monde, solide


def generer(scene):
    source = ET.parse(scene)
    modele = mj.MjModel.from_xml_path(str(scene))
    d = mj.MjData(modele)
    mj.mj_forward(modele, d)
    include = source.find('include')
    robot = ET.parse(scene.parent / include.get('file'))
    asset = robot.find('asset')

    def surface(nom):
        g = next(i for i in range(modele.ngeom) if modele.geom_dataid[i] >= 0
                 and modele.mesh(modele.geom_dataid[i]).name == nom)
        v, f = geometrie(modele, g)
        return modele.geom_bodyid[g], monde(d, g, v), f

    def parent(b):
        return robot.find(f".//worldbody//body[@name='{modele.body(b).name}']")

    def remplacer(b, prefixe):
        for geom in parent(b).findall('geom'):
            if geom.get('mesh', '').startswith(prefixe):
                parent(b).remove(geom)

    def ajouter(nom, b, points):
        sommets = points[ConvexHull(points).vertices]
        centre = sommets.mean(axis=0)
        ET.SubElement(asset, 'mesh', name=nom, vertex=texte((sommets-centre)/1000))
        inverse = d.xmat[b].reshape(3,3).T
        ET.SubElement(parent(b), 'geom', {
            'class': 'collision', 'type': 'mesh', 'mesh': nom,
            'pos': texte(inverse @ (centre/1000 - d.xpos[b])), 'quat': quaternion(inverse),
        })

    corps, v, f = surface('body_top_3dprint')
    remplacer(corps, 'body_top_3dprint_collider_')
    bord = solide(v, f).refine_to_length(2.5)
    points = np.asarray(bord.to_mesh().vert_properties[:, :3])
    azimut = np.arctan2(points[:, 1], points[:, 0])
    rayon = np.linalg.norm(points[:, :2], axis=1)
    # Les arcs se recouvrent légèrement. Les perçages et supports profonds
    # restent sur les STL visuels. Seul le chant haut porte la tête.
    for k in range(32):
        angle = k*np.pi/16
        distance = np.angle(np.exp(1j*(azimut-angle)))
        secteur = np.abs(distance) < np.pi/32 + .015
        haut = points[secteur, 2].max()
        appui = secteur & (points[:, 2] > haut-16.) & (rayon > 38.)
        ajouter(f'body_top_3dprint_collider_secteur_{k}', corps, points[appui])

    tete, avant, _ = surface('head_front_3dprint')
    _, arriere, _ = surface('head_back_3dprint')
    remplacer(tete, 'head_one_3dprint_collider_')
    ajouter('head_one_3dprint_collider_0_fine', tete, np.vstack([avant, arriere]))
    nom = include.get('file').replace('platine', 'emboitement')
    ET.indent(robot)
    robot.write(scene.parent / nom, encoding='utf-8', xml_declaration=True)
    include.set('file', nom)
    source.write(scene.with_name(scene.name.replace('platine','emboitement')), encoding='utf-8',
                 xml_declaration=True)


if __name__ == '__main__':
    for nom in ('scene-platine.xml', 'scene-platine-options.xml'):
        generer(ICI/nom)
