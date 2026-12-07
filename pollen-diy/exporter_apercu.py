"""Exporter pour l'Atelier le mouvement rejoué dans la scène Pollen livrée."""
import numpy as np
from faisceau import mesurer
from verifier import ICI, verifier


def exporter():
    bilan, cycle = {}, []
    m, eveil, dodo = verifier(cycle, True, 'scene-emboitement-options.xml', bilan, pose_video=True)
    if bilan['zones_min'] != 4 or bilan['retour_mm'] >= .35:
        raise ValueError(f'Cycle MG90S hors tolérance : {bilan}')
    poses = np.asarray(cycle, dtype=np.float64)
    debut = bilan['debut_descente']
    reveil = bilan['debut_reveil']
    descente = np.vstack([eveil, poses[debut:reveil], dodo])
    levee = np.vstack([dodo, poses[reveil:]])
    sauvegarder(m, descente, levee)
    print(f'{len(descente)} poses de descente et {len(levee)} de réveil pour {m.nq} coordonnées.')


def sauvegarder(m, descente, levee):
    contenu = dict(descente=descente, levee=levee)
    for nom, poses in list(contenu.items()):
        courbes = []
        resultat = mesurer(m, poses, cartes=True, enregistrer_courbe=courbes.append)
        if resultat['poses_impossibles'] or len(courbes) != len(poses):
            raise ValueError(f'Faisceau incomplet pour {nom}')
        contenu['cable_' + nom] = np.asarray(courbes, dtype=np.float32)
    np.savez_compressed(ICI.parent/'simulation'/'cycle_pollen.npz', **contenu)


if __name__ == '__main__':
    exporter()
