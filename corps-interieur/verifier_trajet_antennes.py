"""Mesurer les jeux des antennes sur les STL au cours d'un cycle enregistré."""
import argparse
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
from butees_antennes import ICI, lire

SIM = ICI.parent / 'simulation'
sys.path.insert(0, str(SIM))
from verifier_repli import ControleAntennes


def verifier(trace):
    scene = SIM / 'reachy_fermeture.xml'
    modele = mj.MjModel.from_xml_path(str(scene))
    data = mj.MjData(modele)
    controle = ControleAntennes(modele)
    fichiers = {a.get('name'): SIM / a.get('file') for a in ET.parse(scene).findall('asset/mesh[@file]')}

    def pose(nom):
        g = modele.geom(nom).id
        j = modele.geom_dataid[g]
        rot = np.empty(9)
        mj.mju_quat2Mat(rot, modele.mesh_quat[j])
        axes = data.geom_xmat[g].reshape(3, 3) @ rot.reshape(3, 3).T
        return axes, 1000 * (data.geom_xpos[g] - axes @ modele.mesh_pos[j])

    noms = ['pollen_antenna_0', 'pollen_antenna_1', 'moyeu_pollen_right', 'moyeu_pollen_left',
            'pollen_antenna_body_0', 'pollen_antenna_body_1']
    mobiles = [lire(fichiers[modele.mesh(modele.geom_dataid[modele.geom(n).id]).name]) for n in noms]
    corps = lire(fichiers['pollen_body_top'])
    minima = np.full(len(noms), 12.)
    jeu_tiges = 12.
    with np.load(trace) as valeurs:
        poses = valeurs['qpos']
        indices = np.unique(np.r_[np.arange(0, len(poses), 10), int(valeurs['depart_reveil']), len(poses)-1])
        for i in indices:
            data.qpos[:] = poses[i]
            mj.mj_kinematics(modele, data)
            axes, origine = pose('pollen_body_top')
            pieces = []
            for j, (nom, solide) in enumerate(zip(noms, mobiles)):
                rotation, centre = pose(nom)
                piece = solide.transform(np.c_[axes.T @ rotation, axes.T @ (centre - origine)])
                minima[j] = min(minima[j], piece.min_gap(corps, minima[j]))
                pieces.append(piece)
            # Lorsque les enveloppes des ressorts sont proches, mesurer sur le filet réel.
            if controle.mesurer(data)[0] < jeu_tiges:
                jeu_tiges = min(jeu_tiges, pieces[0].min_gap(pieces[1], jeu_tiges))
    print('Jeux minimaux au corps (mm)', dict(zip(noms, np.round(minima, 3))))
    print('Jeu minimal entre les deux tiges (mm)', round(jeu_tiges, 3))
    assert np.min(minima) > 1., minima
    assert jeu_tiges > 3., jeu_tiges


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace', type=Path)
    verifier(parser.parse_args().trace)
