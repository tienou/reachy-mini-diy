"""Comparer l'épaisseur radiale sous le chant à celle de la coque de référence."""
import numpy as np
from butees_antennes import ICI, lire


def epaisseurs(coque, direction):
    def rayons(z):
        hits = coque.ray_cast([*(100 * direction), z], [*(32 * direction), z])
        return [np.linalg.norm(hit.position[:2]) for hit in hits]

    bas, haut = 120., 200.
    for _ in range(13):
        milieu = (bas + haut) / 2
        if rayons(milieu):
            bas = milieu
        else:
            haut = milieu
    mesures = []
    for profondeur in (3., 6.):
        exterieur, interieur, *_ = rayons(bas - profondeur)
        mesures.append(exterieur - interieur)
    return np.array(mesures)


def verifier():
    origine = lire(ICI / 'corps-haut-reserves.stl')
    imprime = lire(ICI / 'corps-fermeture.stl')
    mesures = []
    for deg in range(0, 360, 3):
        direction = np.array([np.cos(np.radians(deg)), np.sin(np.radians(deg))])
        reference = epaisseurs(origine, direction)
        actuel = epaisseurs(imprime, direction)
        assert np.all(actuel <= reference + .6), (deg, reference, actuel)
        mesures.append(actuel)
    print('120 coupes, 3 et 6 mm sous le chant, épaisseurs maximales (mm)', np.max(mesures, axis=0).round(2))


if __name__ == '__main__':
    verifier()
