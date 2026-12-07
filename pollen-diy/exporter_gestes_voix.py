"""Exporter les trajets MG90S et le câble associé pour les expressions de l'Atelier."""
import numpy as np
from essai_repli import CONSIGNES
from mouvements import gestes
from faisceau import mesurer
from verifier import ICI, verifier


def sauvegarder(modele, traces):
    archive = {}
    for nom in ('oui+', 'oui-', 'non+', 'non-', 'curiosite+', 'curiosite-'):
        poses = np.asarray(traces[nom][:105:2])
        courbes = []
        bilan = mesurer(modele, poses, cartes=True, enregistrer_courbe=courbes.append)
        if bilan['poses_impossibles'] or len(courbes) != len(poses):
            raise ValueError(f'Faisceau incomplet pour {nom}')
        archive[nom] = poses
        archive['cable_' + nom] = np.asarray(courbes, dtype=np.float32)
    np.savez_compressed(ICI.parent/'simulation/atelier/emotions/mouvements-pollen.npz', **archive)


if __name__ == '__main__':
    m, eveil, _ = verifier([], True, 'scene-emboitement-options.xml', {}, pose_video=True)
    traces, _ = gestes(m, eveil, CONSIGNES)
    sauvegarder(m, traces)
