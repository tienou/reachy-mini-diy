"""Contrôle du dernier tronçon de la paire Q2, jusqu'au point d'entrée EXT."""
import numpy as np

from balayage_gaine import mesurer_jeux
from controle_branches import jeu_segments, segments_proches, vecteurs
from jeu_fil_fin import affiner
from jeu_jr13 import mesurer_sur_maillages
from passage_branches import ICI, SORTIES
from verifier import mj

# Distance de l'ancien bout de tracé au même point de raccord fixe.
REPERE_MM = 6.357533326692046


def jusqu_au_repere(points, centre):
    distances = np.linalg.norm(points-centre, axis=1)
    if distances[0] <= REPERE_MM or np.any(np.diff(distances) >= 0):
        raise ValueError("Le raccord EXT doit rejoindre progressivement son entrée.")
    i = np.flatnonzero(distances < REPERE_MM)[0]
    a, b = points[i-1:i+1]
    u, v = b-a, a-centre
    produit = np.dot(u, v)
    proportion = (-produit - np.sqrt(produit**2 - np.dot(u,u)*(np.dot(v,v)-REPERE_MM**2))) / np.dot(u,u)
    return np.vstack((points[:i], a + proportion*u))


def verifier_raccord(traces, modele, nuages):
    q2 = next(t for t in traces if (t["de"], t["vers"]) == ("Q2", "bornier"))
    if not q2.get("raccord_ext_mm"):
        raise ValueError("Le plan Q2 doit inclure son raccord final jusqu’au bornier EXT.")
    points = np.asarray([q2["points_mm"][-1], *q2["raccord_ext_mm"]])
    centre = np.asarray(SORTIES["bornier"])
    if not np.allclose(points[-1], centre, rtol=0, atol=.001):
        raise ValueError("Le raccord de puissance ne rejoint pas EXT.")
    raccord = dict(q2, points_mm=points.tolist())
    d = mj.MjData(modele)
    mj.mj_forward(modele, d)
    def jeux_fixes(troncon):
        return mesurer_sur_maillages(modele, d, dict(raccord, points_mm=troncon))["par_piece_mm"]
    autres = jeux_fixes(points)
    autres.pop("sortie_bornier_servo")  # Seul contact voulu pour cette paire.
    repere = jeux_fixes(jusqu_au_repere(points, centre))["sortie_bornier_servo"]
    mesurer_jeux([raccord], nuages)
    branches = [raccord if t is q2 else t for t in traces]
    p, ids, rayons = vecteurs(branches)
    i, j = segments_proches(p, ids, rayons, branches, SORTIES, 6.)
    index = next(k for k,t in enumerate(branches) if t is raccord)
    liens = (ids[i] == index) | (ids[j] == index)
    inter, *_ = jeu_segments(p, i[liens], j[liens], rayons)
    mobiles = {"stewart_link_rod", "stewart_link_ball", "stewart_link_ball__2",
               "mp01062_stewart_arm_3", "dc15_a01_horn_dummy", "neck_reference_3dprint"}
    obstacles = [g for g in range(1, modele.ngeom) if modele.geom_dataid[g] >= 0
                 and (modele.geom(g).name or modele.mesh(modele.geom_dataid[g]).name) in mobiles]
    if len(obstacles) != 34:
        raise ValueError("Vérifier la liste des pièces mobiles du cou.")
    jeux_mobiles = {}
    for nom in ("cycle_pollen.npz", "atelier/emotions/mouvements-pollen.npz"):
        with np.load(ICI.parent/"simulation"/nom) as archive:
            for phase in archive.files:
                if not phase.startswith("cable_"):
                    jeux_mobiles[phase] = affiner(modele, archive[phase], obstacles, raccord)
    return {"distance_repere_mm": REPERE_MM, "jeu_jusqu_au_repere_mm": repere,
            "longueur_de_raccord_mm": round(float(np.linalg.norm(np.diff(points,axis=0),axis=1).sum()),2),
            "jeu_autres_maillages_au_neutre_borne_mm": min(autres.values(), default=6.),
            "jeu_autres_fils_au_neutre_borne_mm": float(np.floor(inter.min(initial=6.)*100)/100),
            "jeu_gaine_cycle_gestes_mm": raccord["jeu_gaine_cycle_gestes_mm"],
            "jeu_mobiles_par_mouvement_mm": jeux_mobiles}
