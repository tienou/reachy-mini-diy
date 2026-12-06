"""Comparer la fermeture observée chez Pollen au dodo compact, à caméra identique."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

from controle_repli import enveloppe
from essai_repli import CONSIGNES
from extension import extension_maximale
from faisceau import mesurer
from mouvements import gestes
from verifier import geometrie, mj, monde, solide, verifier
from visibilite import mesurer_yeux


def centrage(modele, poses):
    """Milieu des silhouettes orthographiques, défini par les bords gauche et droit."""
    d = mj.MjData(modele)
    groupes = []
    for noms in [('head_front_3dprint', 'head_back_3dprint'), ('body_top_3dprint', 'body_down_3dprint')]:
        formes = []
        for g in range(modele.ngeom):
            if modele.geom_dataid[g] >= 0 and modele.mesh(modele.geom_dataid[g]).name in noms:
                v, _ = geometrie(modele, g)
                formes.append((g, v[ConvexHull(v).vertices]))
        if len(formes) != 2:
            raise ValueError('Coque incomplète dans la scène.')
        groupes.append(formes)
    ecarts = []
    for q in poses:
        d.qpos[:] = q
        mj.mj_kinematics(modele, d)
        centres = []
        for formes in groupes:
            y = np.concatenate([monde(d, g, v)[:, 1] for g, v in formes])
            centres.append((y.min()+y.max())/2)
        ecarts.append(centres[0]-centres[1])
    return dict(coupure_mm=round(ecarts[0],3), fin_mm=round(ecarts[-1],3),
                maximum_absolu_mm=round(max(abs(x) for x in ecarts),3), poses=len(poses))


def intersection_coques(modele, pose, pieces=('head_front_3dprint','head_back_3dprint')):
    d = mj.MjData(modele)
    d.qpos[:] = pose
    mj.mj_forward(modele, d)
    def piece(nom):
        g = next(i for i in range(modele.ngeom) if modele.geom_dataid[i] >= 0
                 and modele.mesh(modele.geom_dataid[i]).name == nom)
        v, f = geometrie(modele, g)
        return solide(monde(d, g, v), f)
    obstacles = piece(pieces[0])
    for nom in pieces[1:]:
        obstacles += piece(nom)
    return round(abs((piece('body_top_3dprint') ^ obstacles).volume()), 2)


def comparer():
    rapport = {}
    for nom, profond, scene in [('compact', False, 'scene-platine-options.xml'),
                                ('inspire_video', True, 'scene-platine-options.xml'),
                                ('video_centree', True, 'scene-emboitement-options.xml')]:
        cycle, repos, b = [], [], {}
        m, eveil, fin = verifier(cycle, True, scene, b, repos, pose_video=profond)
        visibles = mesurer_yeux(m, [eveil, repos[0], repos[1], repos[10], fin])
        b['surface_visible_pourcent'] = dict(zip(['eveil', 'coupure', '1_s', '10_s', '120_s'], visibles))
        b['empreinte_depuis_coupure'] = enveloppe(m, repos)
        b['centrage'] = centrage(m, repos)
        b['intersection_maillages_coques_mm3'] = intersection_coques(m, fin)
        b['intersection_monture_lunettes_corps_mm3'] = intersection_coques(m, fin, ('glasses_dolder_3dprint',))
        if profond:
            b['faisceau_cycle'] = mesurer(m, cycle, cartes=True)
        if nom == 'video_centree':
            # Réutiliser le modèle calibré par verifier(), y compris ses limites MG90S.
            traces, b['amplitudes_mg90s'] = gestes(m, eveil, CONSIGNES)
            for geste, amplitude in {'non+': 23.71, 'non-': -24.36,
                                     'curiosite+': 17.68, 'curiosite-': -17.63}.items():
                atteint = b['amplitudes_mg90s'][geste]['atteint_deg']
                if np.sign(amplitude)*atteint < abs(amplitude)-.1:
                    raise ValueError(f'Amplitude MG90S réduite pour {geste} : {atteint}°')
            manuel, extension, _ = extension_maximale(m)
            b['faisceau_par_mouvement'] = {}
            for geste, poses in {**traces, 'extension': extension,
                                 'reglage_bride': [manuel]}.items():
                b['faisceau_par_mouvement'][geste] = mesurer(m, poses, cartes=True)
            for geste, essai in {'cycle': b['faisceau_cycle'], **b['faisceau_par_mouvement']}.items():
                minima = [min(essai[k].values()) for k in ('jeux_cartes_mm',
                          'jeux_tete_borne_inferieure_mm', 'jeux_liaisons_borne_inferieure_mm',
                          'jeux_parois_borne_inferieure_mm')]
                if essai['poses_parois'] != essai['poses'] or essai['poses_impossibles'] or min(minima) < 3.:
                    raise ValueError(f'Passage du faisceau hors tolérance pour {geste} : {minima}')
        rapport[nom] = b
    return rapport


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rapport', type=Path, required=True)
    args = parser.parse_args()
    args.rapport.write_text(json.dumps(comparer(), ensure_ascii=False, indent=2, allow_nan=False)
                            + '\n', encoding='utf8')
