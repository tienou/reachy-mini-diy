"""Vérifier le volume balayé et le jeu des deux antennes avec les STL de la scène."""
import mujoco as mj
import numpy as np

from voix import HERE, MouvementVocal


def troncons(modele, geom):
    """Boîtes contenant les triangles découpés en tranches le long de la tige."""
    mesh = modele.mesh(modele.geom_dataid[geom])
    debut, nombre = mesh.vertadr.item(), mesh.vertnum.item()
    sommets = modele.mesh_vert[debut:debut + nombre].astype(float)
    _, axes = np.linalg.eigh(np.cov(sommets.T))
    points = sommets @ axes
    debut, nombre = mesh.faceadr.item(), mesh.facenum.item()
    triangles = modele.mesh_face[debut:debut + nombre]
    aretes = np.vstack([triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]])
    a, b = points[np.unique(np.sort(aretes, axis=1), axis=0)].transpose(1, 0, 2)
    z = points[:, 2]
    bornes = np.linspace(z.min(), z.max(), 33)
    coupes = []
    for limite in bornes:
        traverse = (a[:, 2] < limite) != (b[:, 2] < limite)
        origine, delta = a[traverse], (b - a)[traverse]
        coupes.append(origine + delta * ((limite - origine[:, 2]) / delta[:, 2])[:, None])
    boites = []
    for i, (bas, haut) in enumerate(zip(bornes, bornes[1:])):
        section = np.vstack([coupes[i], points[(z >= bas) & (z <= haut)], coupes[i + 1]])
        boites.append([section.min(0), section.max(0)])
    bas, haut = np.transpose(boites, (1, 0, 2))
    return axes, (bas + haut) / 2, (haut - bas) / 2


class ControleAntennes:
    def __init__(self, modele):
        geoms = [modele.geom(f'pollen_antenna_{i}').id for i in range(2)]
        self.troncons = {geom: troncons(modele, geom) for geom in geoms}
        self.supports = {}
        self.visserie = {}
        for g in range(modele.ngeom):
            nom = modele.geom(g).name or ''
            if nom.startswith(('bride_', 'pollen_antenna_body_', 'moyeu_pollen_')):
                mesh = modele.mesh(modele.geom_dataid[g])
                debut = mesh.vertadr.item()
                self.supports[g] = modele.mesh_vert[debut:debut + mesh.vertnum.item()]
            if nom.startswith(('vis_bride_', 'ecrou_bride_')):
                self.visserie[g] = modele.geom_size[g, :2].copy()

    def mesurer(self, data):
        boites = []
        for g, (axes, centres, rayons) in self.troncons.items():
            rotation = data.geom_xmat[g].reshape(3, 3) @ axes
            boites.append((rotation, centres @ rotation.T + data.geom_xpos[g], rayons))
        # Une séparation sur un seul axe suffit. Prendre le meilleur minorant
        # pour chaque paire de tronçons, puis la paire la plus proche.
        rot_a, rot_b = (b[0].T for b in boites)
        normales = np.vstack([np.eye(3), rot_a, rot_b, np.cross(rot_a[:, None], rot_b).reshape(-1, 3)])
        normes = np.linalg.norm(normales, axis=1)
        normales = normales[normes > 1e-8] / normes[normes > 1e-8, None]
        intervalles = []
        for rotation, centres, rayons in boites:
            milieu = centres @ normales.T
            marge = rayons @ np.abs(rotation.T @ normales.T)
            intervalles.append((milieu - marge, milieu + marge))
        (a, b), (c, d) = intervalles
        jeu = np.maximum(a[:, None] - d, c - b[:, None]).max(axis=2).min()
        # Les trois premiers axes sont ceux du monde.
        bas = np.minimum(a.min(0), c.min(0))[:3]
        haut = np.maximum(b.max(0), d.max(0))[:3]
        for g, sommets in self.supports.items():
            points = sommets @ data.geom_xmat[g].reshape(3, 3).T + data.geom_xpos[g]
            bas, haut = np.minimum(bas, points.min(0)), np.maximum(haut, points.max(0))
        for g, (rayon, demi_longueur) in self.visserie.items():
            axe = data.geom_xmat[g].reshape(3, 3)[:, 2]
            etendue = np.abs(axe) * demi_longueur + rayon * np.sqrt(np.maximum(0, 1 - axe**2))
            bas = np.minimum(bas, data.geom_xpos[g] - etendue)
            haut = np.maximum(haut, data.geom_xpos[g] + etendue)
        return 1000 * jeu, 1000 * bas, 1000 * haut


if __name__ == '__main__':
    modele = mj.MjModel.from_xml_path(str(HERE / 'reachy_105.xml'))
    data = mj.MjData(modele)
    mj.mj_forward(modele, data)
    mouvement = MouvementVocal(modele, data)
    controle = ControleAntennes(modele)
    jeu_min = float('inf')
    for i in range(800):
        # Un cycle complet, puis une inversion dans chaque sens en cours de route.
        commande = {0: 'DODO', 220: 'REVEIL', 400: 'DODO', 480: 'REVEIL', 535: 'DODO'}.get(i)
        mouvement.avancer(modele, data, commande)
        jeu, bas, haut = controle.mesurer(data)
        jeu_min = min(jeu_min, jeu)
        assert jeu >= 3, (i, jeu)
        assert np.max(np.abs([bas[:2], haut[:2]])) <= 77.5, (i, bas, haut)
    assert mouvement.etat == 'endormi'
    print(f'Jeu garanti aux positions échantillonnées toutes les 20 ms : {jeu_min:.2f} mm.')
