"""Tester une ouverture dans les supports sur une copie géométrique en mémoire."""
import json

import manifold3d as md
import numpy as np

from controle_connecteurs import enveloppe
from essai_bague import Etude, HERE, ROOT, geometrie, mj, solide


def verifier():
    modele = Etude(ROOT / "pollen-diy/scene-compact-k.xml")
    essais = json.loads((HERE / "essai-sorties-mg90s.json").read_bytes())
    for prise, cote in (("JR15", "l"), ("JR17", "r")):
        nom = f"antenna_holder_{cote}_3dprint"
        ident = next(i for i in range(modele.m.ngeom)
                     if modele.m.geom_type[i] == mj.mjtGeom.mjGEOM_MESH
                     and modele.m.mesh(modele.m.geom_dataid[i]).name == nom)
        v, f = geometrie(modele.m, ident)
        r = modele.d.geom_xmat[ident].reshape(3, 3)
        support = solide(v @ r.T + 1000 * modele.d.geom_xpos[ident], f)
        trajet = essais[prise]
        v, f = enveloppe(trajet["points"], 0, prise, trajet["normales"])
        intersection = (support ^ solide(v, f)).volume()
        anneaux = v.reshape(-1, 4, 3)
        sphere = md.Manifold.sphere(3.35, 20)
        decoupe = support
        for a, b in zip(anneaux, anneaux[1:]):
            troncon = md.Manifold.hull_points(np.vstack([a, b]))
            if troncon.min_gap(support, 3.5) < 3.5:
                decoupe -= troncon.minkowski_sum(sphere)
        volumes = sorted((s.volume() for s in decoupe.decompose() if s.volume() > .001), reverse=True)
        print(f"{prise} : intersection {intersection:.2f} mm³, "
              f"volumes après découpe {[round(x, 1) for x in volumes]} mm³")


if __name__ == "__main__":
    verifier()
