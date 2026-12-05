"""Faire jouer tout le catalogue dans MuJoCo, puis mesurer l'encombrement au repos."""
import mujoco as mj
import numpy as np

from voix import HERE, EMOTIONS, MouvementVocal
from verifier_repli import ControleAntennes


def enveloppe(modele, data):
    bornes = []
    for geom in range(modele.ngeom):
        if modele.geom_type[geom] != mj.mjtGeom.mjGEOM_MESH:
            continue
        mesh = modele.geom_dataid[geom]
        debut = modele.mesh_vertadr[mesh]
        sommets = modele.mesh_vert[debut:debut + modele.mesh_vertnum[mesh]]
        monde = sommets @ data.geom_xmat[geom].reshape(3,3).T + data.geom_xpos[geom]
        bornes.extend([monde.min(axis=0), monde.max(axis=0)])
    return np.ptp(bornes, axis=0)*1000


def verifier(fichier):
    m = mj.MjModel.from_xml_path(str(HERE / fichier))
    d = mj.MjData(m)
    mj.mj_forward(m, d)
    mouvement = MouvementVocal(m, d)
    antennes=ControleAntennes(m)
    for commande in ["OUI", *EMOTIONS]:
        poses = []
        for i in range(1500):
            mouvement.avancer(m,d,commande if i == 0 else None)
            poses.append(mouvement.robot.pose(d))
            if mouvement.robot.fermeture and i%2==0:
                assert antennes.mesurer(d)[0]>3, commande
            assert np.isfinite(d.qpos).all() and not d.warning.number.any(), commande
            if mouvement.etat == "éveillé":
                break
        assert 1 < i < 1499, commande
        if commande == "OUI":
            assert np.ptp(poses, axis=0)[1] > 22
        print(commande, np.ptp(poses, axis=0).round(1))
    for i in range(350):
        cmd = "CURIOSITE" if i == 0 else "DODO" if i == 30 else None
        mouvement.avancer(m,d,cmd)
    assert mouvement.etat == "endormi" and mouvement.contacts_porteurs(d) == 4
    assert np.all(d.actuator_force == 0)
    dims = enveloppe(m,d)
    hauteur_max=240 if mouvement.robot.fermeture else 324
    assert max(dims[:2]) < 155.01 and dims[2] < hauteur_max, dims
    ecart, _, _ = ControleAntennes(m).mesurer(d)
    assert ecart >= 3, ecart
    print("Enveloppe XYZ en mm", dims.round(1), "jeu minimal garanti en mm", round(ecart,1))
    for i in range(200):
        mouvement.avancer(m,d,"REVEIL" if i == 0 else None)
    assert mouvement.etat == "éveillé" and not m.opt.disableactuator


if __name__ == "__main__":
    for fichier in ('reachy_105.xml','reachy_fermeture.xml'):
        verifier(fichier)
