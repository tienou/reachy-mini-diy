"""Jeux des 34 autres cordons. controler_six mesure séparément le maillage du DHT22."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from six_biellettes import CAO, mj, pieces_archivees, union
sys.path.insert(0, str(CAO.parent/"simulation"))
from passages_cables import PIED, TORSE, TETE, PRISES_PIED


def points_surface(piece):
    maillage = piece.to_mesh()
    triangles = maillage.vert_properties[:, :3][maillage.tri_verts]
    points = []
    while len(triangles):
        longueurs = np.linalg.norm(triangles-np.roll(triangles, -1, axis=1), axis=2)
        finis = longueurs.max(axis=1) <= .45
        points.append(triangles[finis].mean(axis=1))
        triangles = triangles[~finis]
        if len(triangles):
            cote = longueurs[~finis].argmax(axis=1)
            a, b, c = [triangles[np.arange(len(cote)), (cote+k)%3] for k in range(3)]
            milieu = (a+b)/2
            triangles = np.concatenate([np.stack([a, milieu, c], axis=1),
                                        np.stack([milieu, b, c], axis=1)])
    return cKDTree(np.concatenate(points))


def branche(dossier, phase, numero):
    modele = mj.MjModel.from_xml_path(str(dossier/"scene.xml"))
    d = mj.MjData(modele)
    mj.mj_forward(modele, d)
    bras = d.body("dc15_a01_horn_dummy"+("" if numero == 1 else f"_{numero}"))
    reperes = (PIED, TORSE, TETE)
    depart = [(d.body(n).xpos.copy()*1000, d.body(n).xmat.reshape(3, 3).copy()) for n in reperes]
    poses = np.load(dossier/"poses.npz")[phase]
    rotations, origines = [], []
    for q in poses:
        d.qpos[:] = q
        mj.mj_kinematics(modele, d)
        rb = bras.xmat.reshape(3, 3).T
        rotations.append([rb@d.body(n).xmat.reshape(3, 3)@r0.T for n, (_, r0) in zip(reperes, depart)])
        origines.append([1000*rb@(d.body(n).xpos-bras.xpos)-r@p0
                         for n, r, (p0, _) in zip(reperes, rotations[-1], depart)])
    rotations, origines = np.array(rotations), np.array(origines)
    piece = union(pieces_archivees(dossier, modele, bras.id, numero).values())
    arbre = points_surface(piece)
    bb = np.array(piece.bounding_box())
    traces = json.loads((CAO/"passages-branches.json").read_bytes())
    resultat = {}
    for trace in traces:
        de, vers = trace["de"], trace["vers"]
        if (de, vers) == ("GPIO", "DHT22"):
            continue
        a = reperes.index(PIED if de in PRISES_PIED else TORSE)
        b = reperes.index(PIED if vers in PRISES_PIED else TORSE)
        if de == "jonction tête":
            a = b = reperes.index(TETE)
        p = np.array([trace["sorties_prises_mm"][0], *trace["points_mm"], *trace.get("raccord_ext_mm", []),
                      *trace.get("raccord_usb_mm", []), trace["sorties_prises_mm"][1]])
        p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-8]]
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        # Conserver tous les sommets originaux et limiter le pas à 0,25 mm.
        s = np.unique(np.r_[arc, np.linspace(0, arc[-1], 1+int(np.ceil(arc[-1]/.25)))])
        indices = np.searchsorted(arc, s, side="right").clip(1, len(arc)-1)
        alpha = ((s-arc[indices-1])/(arc[indices]-arc[indices-1]))[:, None]
        rayon = 1.03*trace["rayon_enveloppe_mm"]
        poids = (arc/arc[-1])[:, None]
        # Les huit coins bornent le déplacement affine de toute la branche.
        boite = np.array(np.meshgrid(*zip(p.min(0), p.max(0)))).reshape(3, -1).T
        coins = [boite @ rotations[:, k].transpose(0, 2, 1)+origines[:, k, None] for k in {a, b}]
        def distance(lo, hi):
            mid = (lo+hi)//2
            delta = max(np.linalg.norm(c[lo:hi+1]-c[mid], axis=2).max() for c in coins)
            points = p @ rotations[mid, a].T+origines[mid, a]
            if a != b:
                points += (p @ rotations[mid, b].T+origines[mid, b]-points)*poids
            ecart = np.maximum(0, np.maximum(bb[:3]-points.max(0), points.min(0)-bb[3:]))
            limite = .85
            borne = np.linalg.norm(ecart)-delta-rayon
            if borne >= limite:
                return limite
            pts = points[indices-1]+alpha*(points[indices]-points[indices-1])
            # Au moins une extrémité doit être extérieure à la pièce sur l'intervalle.
            dehors = np.any(np.linalg.norm(np.maximum(0, np.maximum(bb[:3]-pts[[0,-1]],
                                        pts[[0,-1]]-bb[3:])), axis=1) > delta+rayon)
            ecarts = np.linalg.norm(np.maximum(0, np.maximum(bb[:3]-pts, pts-bb[3:])), axis=1)
            pas = np.linalg.norm(np.diff(pts, axis=0), axis=1).max()/2
            erreur = .301+pas+delta+rayon
            proche = pts[ecarts < limite+erreur]
            mesure = min(limite, arbre.query(proche)[0].min()-erreur) if len(proche) else limite
            if mesure >= limite or lo == hi or delta < .005:
                return mesure if dehors else min(0., mesure)
            return min(distance(lo, mid), distance(mid+1, hi))
        valeur = min(distance(i, min(i+31, len(poses)-1)) for i in range(0, len(poses), 32))
        resultat[f"{de} → {vers}"] = float(np.floor(valeur*1000)/1000)
    (dossier/f"cordons-{phase}-{numero}.json").write_text(json.dumps(resultat, indent=2, ensure_ascii=False)+"\n","utf8")
    print(phase, numero, sorted(resultat.items(), key=lambda e:e[1])[:2], flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dossier", type=Path)
    cli.add_argument("numero", type=int, choices=range(1, 7))
    args = cli.parse_args()
    for phase in ("descente", "repos", "reveil"):
        branche(args.dossier.resolve(), phase, args.numero)
