"""Comparer des poses rigides de STL en mm. Aucune modification du STL source."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull, QhullError

ROOT = Path(__file__).resolve().parents[2]
PIECES = ROOT / "pollen-diy/etudes/henge-sous-roulement/rotation-dans-alesage/flanc-moteur/fixations/pieces"
TRIANGLE = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])
COUCHE = 0.20


def lire(path):
    raw = path.read_bytes()
    count = int.from_bytes(raw[80:84], "little")
    if len(raw) != 84 + 50 * count:
        raise ValueError(f"STL binaire attendu : {path}")
    return hashlib.sha256(raw).hexdigest(), np.frombuffer(raw, TRIANGLE, count, 84)["v"].astype(float)


def matrice(a, b):
    """Rotation extrinsèque X puis Y autour des axes fixes du plateau."""
    sx, sy = np.sin(np.radians([a, b]))
    cx, cy = np.cos(np.radians([a, b]))
    return np.array([[cy, sy*sx, sy*cx], [0, cx, -sx], [-sy, cy*sx, cy*cx]])


def angles(up):
    return [round(float(np.degrees(np.arctan2(up[1], up[2]))), 4),
            round(float(np.degrees(-np.arcsin(np.clip(up[0], -1, 1)))), 4)]


def directions(aires, normales):
    candidats = list(np.vstack((np.eye(3), -np.eye(3))))
    bins, indices = np.unique(normales.round(2), axis=0, return_inverse=True)
    total = np.bincount(indices, weights=aires)
    for i in np.argsort(total)[-18:][::-1]:
        if total[i] < 0.5:
            continue
        normale = np.average(normales[indices == i], axis=0, weights=aires[indices == i])
        direction = -normale / np.linalg.norm(normale)
        if all(direction @ u < .99996 for u in candidats):
            candidats.append(direction)
    return candidats


def examiner(tris):
    vector = np.cross(tris[:, 1]-tris[:, 0], tris[:, 2]-tris[:, 0])
    size = np.linalg.norm(vector, axis=1)
    valid = size > 1e-8
    tris, vector, size = tris[valid], vector[valid], size[valid]
    normales, aires = vector / size[:, None], size / 2
    # Centroïde volumique signé de chaque tétraèdre (référence proche pour la précision).
    origine = tris.mean(axis=(0, 1))
    v = tris - origine
    volumes = (v[:, 0] * np.cross(v[:, 1], v[:, 2])).sum(axis=1)
    centre = origine + np.average(v.sum(axis=1)/4, axis=0, weights=volumes)
    poses = []
    for up in directions(aires, normales):
        ax, ay = angles(up)
        rot = matrice(ax, ay)
        up = rot[2]
        z = tris @ up
        z -= z.min()
        height = z.max()
        cos = -normales @ up
        # Vraie face plane en contact (tolérance 0,025 mm de coplanarité).
        flat = (z.max(axis=1) < .025) & (cos > .995)
        contact = np.sum(aires[flat] * cos[flat])
        if not flat.any():
            hull_area, margin = 0., -999.
        else:
            xy = np.unique((tris[flat].reshape(-1, 3) @ rot[:2].T).round(5),axis=0)
            try:
                hull = ConvexHull(xy)
                hull_area = hull.volume
                margin = -np.max(hull.equations[:, :2] @ (rot[:2] @ centre) + hull.equations[:, 2])
            except QhullError:
                hull_area, margin = 0., -999.
        avg_z = z.mean(axis=1)
        under = (cos > np.cos(np.radians(45))+1e-6) & (avg_z > COUCHE)
        area = aires[under] * cos[under]
        # Le proxy pondère modérément les plafonds hauts ; ce n’est pas un volume de support.
        burden = float(np.sum(area * (1 + .12 * np.sqrt(avg_z[under]))))
        poses.append(dict(x=ax, y=ay, hauteur_mm=round(float(height), 2),
                          contact_mm2=round(float(contact), 2), assise_mm2=round(float(hull_area), 2),
                          marge_centre_mm=round(float(margin), 2),
                          surplomb_mm2=round(float(area.sum()), 2), indice=round(burden, 2)))
    best_contact = max(o["contact_mm2"] for o in poses)
    def score(p):
        adequate = p["contact_mm2"] >= max(.25, min(30., .08*best_contact)) and p["marge_centre_mm"] > .05
        return (not adequate, p["indice"], -p["contact_mm2"], p["hauteur_mm"])
    return sorted(poses,key=score)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sortie", type=Path, default=ROOT/"build/imprimabilite-jr/orientations.json")
    args = parser.parse_args()
    args.sortie.parent.mkdir(parents=True,exist_ok=True)
    fichiers = sorted((ROOT/"impression-mm").rglob("*.stl")) + sorted(PIECES.glob("*.stl"))
    mesures = {}
    for f in fichiers:
        sha, v = lire(f)
        mesures[f.relative_to(ROOT).as_posix()] = dict(sha256=sha, poses=examiner(v))
    args.sortie.write_text(json.dumps(mesures,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"{len(mesures)} STL examinés")


if __name__ == "__main__":
    main()
