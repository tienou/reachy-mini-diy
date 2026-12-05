"""Vérifier la dépose, la coupure de couple et la reprise depuis le repos."""
import mujoco as mj
import numpy as np

from voix import HERE, MouvementVocal
from verifier_repli import ControleAntennes


def verifier(portee_manquante=False, fichier='reachy_105.xml'):
    modele = mj.MjModel.from_xml_path(str(HERE/fichier))
    if portee_manquante:
        for g in range(modele.ngeom):
            nom=modele.geom(g).name or ''
            if nom=='assise_0' or (nom.startswith('chant_') and int(nom[6:])<90):
                modele.geom_conaffinity[g]=0
                modele.geom_contype[g]=0
    data = mj.MjData(modele)
    mj.mj_forward(modele, data)
    mouvement = MouvementVocal(modele, data)
    tangage_initial = mouvement.robot.pose(data)[1]
    for i in range(250):
        mouvement.avancer(modele, data, 'DODO' if i == 0 else None)
    if portee_manquante:
        assert mouvement.etat == 'pose sur appui' and not modele.opt.disableactuator
    else:
        assert mouvement.etat == 'endormi'
        antennes = ControleAntennes(modele)
        z_repos = data.site_xpos[mouvement.robot.head, 2]
        for i in range(6000):
            mouvement.avancer(modele, data, 'OUI' if i == 3000 else None)
            assert mouvement.contacts_porteurs(data) == 4 and np.all(data.actuator_force == 0)
            assert abs(data.site_xpos[mouvement.robot.head, 2]-z_repos) < .00025
            if i % 50 == 0:
                jeu, bas, haut = antennes.mesurer(data)
                assert jeu >= 3 and np.max(np.abs([bas[:2], haut[:2]])) <= 77.5
                assert haut[2] + 4 < 324  # Le dessous du pied est à z = -4 mm.
        mesure = data.actuator_length.copy()
        mouvement.appliquer(data, 'REVEIL')
        assert np.allclose(data.ctrl, mesure)
    for i in range(200):
        mouvement.avancer(modele, data, 'REVEIL' if i == 0 else None)
    assert mouvement.etat == 'éveillé' and not modele.opt.disableactuator
    assert abs(mouvement.robot.pose(data)[1]-tangage_initial) < 1 and not np.any(data.warning.number)


if __name__ == '__main__':
    for fichier in ('reachy_105.xml', 'reachy_fermeture.xml'):
        verifier(fichier=fichier)
        verifier(portee_manquante=True, fichier=fichier)
    print('Repos de deux minutes sans couple, refus de coupure sur trois appuis et réveil vérifiés.')
