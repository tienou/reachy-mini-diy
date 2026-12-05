"""Vérifier le sens du regard et la priorité du sommeil face aux détections."""
from unittest.mock import patch

import mujoco as mj
import numpy as np

from atelier import Atelier
from voix import HERE, MouvementVocal


@patch('atelier.time.monotonic', return_value=100.)
def verifier(horloge):
    atelier = Atelier()
    m = mj.MjModel.from_xml_path(str(HERE/'reachy_105.xml'))
    d = mj.MjData(m)
    mj.mj_forward(m, d)
    mouvement = MouvementVocal(m, d)

    def avancer(frames, commande=None):
        for i in range(frames):
            mouvement.avancer(m, d, commande if i == 0 else None, atelier.cible_fraiche())
            atelier.autoriser_suivi(mouvement.etat == 'éveillé')

    for x, y in ((-1, -1), (1, 1)):
        atelier.recevoir_visage(atelier.generation, [x, y])
        avancer(80)
        _, pitch, yaw = mouvement.robot.pose(d)
        assert pitch*y > 3 and -yaw*x > 7
    ancienne_generation = atelier.generation
    avancer(150, 'DODO')
    atelier.recevoir_visage(ancienne_generation, [-1, -1])
    assert mouvement.etat == 'endormi' and atelier.cible_fraiche() is None
    assert mouvement.contacts_porteurs(d) == 4 and np.all(d.actuator_force == 0)
    avancer(180, 'REVEIL')
    atelier.recevoir_visage(ancienne_generation, [1, 1])
    assert atelier.cible_fraiche() is None and abs(mouvement.robot.pose(d)[2]) < 1
    atelier.recevoir_visage(atelier.generation, [-1, 0])
    avancer(80)
    assert mouvement.robot.pose(d)[2] > 7
    horloge.return_value += 1.
    avancer(150)
    assert max(abs(mouvement.robot.pose(d))) < 1


if __name__ == '__main__':
    verifier()
    print('Directions, perte du visage, dodo et reprise vérifiés.')
