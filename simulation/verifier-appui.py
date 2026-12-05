"""Vérifier la dépose, la coupure de couple et la reprise depuis le repos."""
import mujoco as mj
import numpy as np

from voix import HERE, MouvementVocal


def verifier(portee_manquante=False):
    modele = mj.MjModel.from_xml_path(str(HERE/'reachy_105.xml'))
    if portee_manquante:
        modele.geom('assise_0').conaffinity = 0
        modele.geom('assise_0').contype = 0
    data = mj.MjData(modele)
    mj.mj_forward(modele, data)
    mouvement = MouvementVocal(modele, data)
    for i in range(250):
        mouvement.avancer(modele, data, 'DODO' if i == 0 else None)
    if portee_manquante:
        assert mouvement.etat == 'pose sur appui' and not modele.opt.disableactuator
    else:
        assert mouvement.etat == 'endormi'
        z_repos = data.site_xpos[mouvement.robot.head, 2]
        for i in range(6000):
            mouvement.avancer(modele, data, 'OUI' if i == 3000 else None)
            assert mouvement.contacts_porteurs(data) == 4 and np.all(data.actuator_force == 0)
            assert abs(data.site_xpos[mouvement.robot.head, 2]-z_repos) < .00025
        mesure = data.actuator_length.copy()
        mouvement.appliquer(data, 'REVEIL')
        assert np.allclose(data.ctrl, mesure)
    for i in range(200):
        mouvement.avancer(modele, data, 'REVEIL' if i == 0 else None)
    assert mouvement.etat == 'éveillé' and not modele.opt.disableactuator
    assert abs(mouvement.robot.pose(data)[1]) < 1 and not np.any(data.warning.number)


if __name__ == '__main__':
    verifier()
    verifier(portee_manquante=True)
    print('Repos de deux minutes sans couple, refus de coupure sur trois appuis et réveil vérifiés.')
