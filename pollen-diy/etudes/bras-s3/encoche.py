"""Contre-plaque et enveloppe balayée de la visserie S3, en mm au neutre."""
import json
from pathlib import Path

import numpy as np

from adapter import BASE, CAO, ICI, SORTIE, VARIANTE_S3, pieces
from cao import M, union, exporter
from controle import coins
from verifier import mj, geometrie, solide, verifier

SCENE = SORTIE.with_name(f"{SORTIE.name}-{VARIANTE_S3}") / "scene.xml"
TRAVAIL = CAO.parent / "build" / "controle-encoche"
TRAVAIL.mkdir(parents=True, exist_ok=True)

def solide_monde(m, d, i):
    return solide(*geometrie(m, i)).transform(np.c_[d.geom_xmat[i].reshape(3, 3), d.geom_xpos[i] * 1000])


def cycle_reference():
    if (BASE / "cycle.npz").exists():
        return BASE / "cycle.npz"
    # L'archive publique d'assemblage de la bêta 28 contient la scène, sans cache cinématique.
    chemin = TRAVAIL / "cycle-reference-b28.npz"
    if not chemin.exists():
        poses, bilan = [], {}
        verifier(poses, True, str(SCENE), bilan, [], pose_video=True)
        i, j = bilan["debut_descente"], bilan["debut_reveil"]
        np.savez(chemin, descente=poses[i:j], levee=poses[j:])
    return chemin

def repere_et_cycle():
    m = mj.MjModel.from_xml_path(str(SCENE))
    d = mj.MjData(m)
    mj.mj_forward(m, d)
    corps = d.body("body_down_3dprint")
    origine = corps.xpos.copy() * 1000
    rotation = corps.xmat.reshape(3, 3).copy()
    bras = d.body("dc15_a01_horn_dummy_3")
    traces = {}
    with np.load(cycle_reference()) as cycle:
        for phase, poses in cycle.items():
            transformations = []
            for q in poses:
                d.qpos[:] = q
                mj.mj_kinematics(m, d)
                inverse = rotation @ corps.xmat.reshape(3, 3).T
                transformations.append(np.c_[inverse @ bras.xmat.reshape(3, 3),
                                              origine + 1000 * inverse @ (bras.xpos - corps.xpos)])
            traces[phase] = np.array(transformations)
    mj.mj_resetData(m, d)
    mj.mj_forward(m, d)
    return m, d, traces

def encoche(m, d, traces):
    vis = pieces(VARIANTE_S3)["fixations_m2"]
    matrices = np.concatenate(list(traces.values()))
    rayons = []
    for composant in vis.decompose():
        angles = coins(composant.bounding_box())
        positions = angles @ matrices[:, :, :3].transpose(0, 2, 1) + matrices[:, None, :, 3]
        rayons.append(M.hull_points(positions.reshape(-1, 3)).minkowski_sum(M.sphere(3.2, 20)))
    reserve = union(rayons)
    plaque = solide_monde(m, d, m.geom("contreplaque_henge_servo").id)
    return plaque, plaque - reserve, vis, reserve

def cordon(points, rayon):
    boule = M.sphere(rayon * 1.03, 20)
    return union([M.batch_hull([boule.translate(a), boule.translate(b)])
                  for a, b in zip(points, points[1:]) if np.linalg.norm(a-b) > 1e-6])

def trace_initiale():
    donnees = json.loads((ICI / "fil-dht22.json").read_text("utf8"))
    return np.array(donnees["points_avec_extremites_mm"])

if __name__ == "__main__":
    m, d, traces = repere_et_cycle()
    plaque, candidate, vis, reserve = encoche(m, d, traces)
    for nom, piece in [("plaque-initiale", plaque), ("plaque-encoche", candidate), ("reserve", reserve)]:
        exporter(TRAVAIL / f"{nom}.stl", piece)
