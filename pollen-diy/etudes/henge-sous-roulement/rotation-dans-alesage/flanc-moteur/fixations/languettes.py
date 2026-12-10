"""Dégagements symétriques dans les deux extrémités libres de la jupe."""
import numpy as np

from base_etude import M, d, poses, setpose


def outil_corps():
    coin = np.array([-26.79, 51.42])
    radial = np.array([-.474, .8805])
    transversal = np.array([radial[1], -radial[0]])
    points = [[*(coin + t*radial + s*transversal), z]
              for t in (-8., 3.) for s in (-4., 3.) for z in (8., 35.)]
    outil = M.hull_points(np.array(points))
    return outil + outil.mirror((1, 0, 0))


def jupe_imprimable(jupe):
    setpose(poses["repos"][0])
    corps = d.body("body_down_3dprint")
    repere = np.c_[corps.xmat.reshape(3, 3), 1000*corps.xpos]
    finale = jupe - outil_corps().transform(repere)
    if len(finale.decompose()) != 1:
        raise ValueError("La jupe doit rester d’un seul tenant")
    return finale.translate([0., 0., -finale.bounding_box()[2]])
