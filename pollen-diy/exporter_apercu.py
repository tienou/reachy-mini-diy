"""Exporter pour l'Atelier le mouvement rejoué dans la scène Pollen livrée."""
import numpy as np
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
    np.savez_compressed(ICI.parent/'simulation'/'cycle_pollen.npz', descente=descente, levee=levee)
    print(f'{len(descente)} poses de descente et {len(levee)} de réveil pour {m.nq} coordonnées.')


if __name__ == '__main__':
    exporter()
