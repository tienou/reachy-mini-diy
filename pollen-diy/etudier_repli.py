"""Limite du repli avec les axes, les tiges et la pose de tête du prototype centré."""
import json

import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

from verifier import ICI, geometrie, mj, monde


def mesurer(modele, pose_dodo, pas_deg=.1):
    """Borner le débord de chaque tige sur toute la course d'un MG90S."""
    d = mj.MjData(modele)
    d.qpos[:] = pose_dodo
    mj.mj_kinematics(modele, d)
    bas_pied = min(monde(d, i, geometrie(modele, i)[0])[:, 2].min()
                   for i in range(modele.ngeom) if modele.geom_dataid[i] >= 0
                   and modele.mesh(modele.geom_dataid[i]).name == 'body_foot_3dprint')
    mesures = {}
    for cote in ('right', 'left'):
        joint = d.joint(cote + '_antenna')
        corps = modele.jnt_bodyid[joint.id]
        geom = next(i for i in np.flatnonzero(modele.geom_bodyid == corps)
                    if modele.mesh(modele.geom_dataid[i]).name == 'antenna')
        v = monde(d, geom, geometrie(modele, geom)[0])
        pivot = joint.xanchor * 1000
        axe = joint.xaxis.copy()
        sommets = v[ConvexHull(v).vertices] - pivot
        rayon = np.linalg.norm(np.cross(sommets, axe), axis=1).max()
        lo, hi = modele.jnt_range[joint.id]
        angles = np.linspace(lo, hi, int(np.ceil(np.rad2deg(hi-lo)/pas_deg)) + 1)
        # Distance maximale d'un sommet entre une position et l'échantillon le plus proche.
        marge = 2 * rayon * np.sin((angles[1]-angles[0])/4)
        prof = []
        debords = []
        hauteurs_dans_le_pied = []
        for angle in angles:
            rotation = Rotation.from_rotvec(axe * (angle-joint.qpos.item()))
            points = rotation.apply(sommets) + pivot
            hauteur = points[:, 2].max() - bas_pied
            debord = np.abs(points[:, :2]).max() - 77.5
            if debord <= marge:
                hauteurs_dans_le_pied.append(hauteur)
            if hauteur <= 240 + marge:
                # Le pied est carré et centré sur l'origine. Une rotation du carton
                # ou un décalage de la tête ne correspondrait pas au dodo demandé.
                debords.append(debord)
                prof.append(max(-points[:, 0].min(), 77.5) + max(points[:, 0].max(), 77.5))
        mesures[cote] = dict(pas_deg=pas_deg, echantillons=len(angles),
                             marge_interpolation_mm=round(float(marge), 4),
                             hauteur_min_dans_carre_mm=float(np.floor((min(hauteurs_dans_le_pied)-marge)*100)/100)
                             if hauteurs_dans_le_pied else None,
                             debord_inevitable_mm=float(np.floor((min(debords)-marge)*100)/100),
                             profondeur_min_bornee_mm=float(np.floor((min(prof)-2*marge)*100)/100))
    return mesures


if __name__ == '__main__':
    modele = mj.MjModel.from_xml_path(str(ICI/'scene-emboitement-options.xml'))
    with np.load(ICI.parent/'simulation'/'cycle_pollen.npz', allow_pickle=False) as cycle:
        resultat = mesurer(modele, cycle['descente'][-1])
    print(json.dumps(resultat, indent=2))
