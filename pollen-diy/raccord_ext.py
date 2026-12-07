"""Contrôle du dernier tronçon de la paire Q2, jusqu'au point d'entrée EXT."""
import numpy as np

from balayage_gaine import mesurer_jeux
from controle_branches import jeu_segments, segments_proches, vecteurs
from jeu_fil_fin import affiner
from jeu_jr13 import mesurer_sur_maillages
from passage_branches import ICI, SORTIES
from verifier import geometrie, mj, monde, solide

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



def jeu_boitier_biellette(modele, poses, ids):
    """Borne de séparation entre le boîtier EXT et les solides de la biellette nº 2."""
    d = mj.MjData(modele)
    mj.mj_forward(modele, d)
    torse = d.body("body_down_3dprint")
    origine = torse.xpos.copy() * 1000
    base = torse.xmat.reshape(3, 3).copy()
    g = modele.geom("sortie_bornier_servo").id
    v, f = geometrie(modele, g)
    boitier = solide(monde(d, g, v), f)
    rotations, translations = [], []
    for pose in poses:
        d.qpos[:] = pose
        mj.mj_kinematics(modele, d)
        r = base @ torse.xmat.reshape(3, 3).T
        rotations.append(r @ d.geom_xmat[ids].reshape(-1, 3, 3))
        translations.append(origine + 1000 * (d.geom_xpos[ids] - torse.xpos) @ r.T)
    borne = 10.
    for j, index in enumerate(ids):
        v, f = geometrie(modele, index)
        volume = solide(v, f)
        rayon = np.linalg.norm(v, axis=1).max()
        rr, tt = np.asarray(rotations)[:, j], np.asarray(translations)[:, j]
        k = 0
        while k < len(poses):
            derive = np.linalg.norm(tt[k:k+96] - tt[k], axis=1)
            derive += rayon * np.linalg.norm(rr[k:k+96] - rr[k], axis=(1, 2))
            stop = np.flatnonzero(derive > .06)
            n = int(stop[0]) if len(stop) else len(derive)
            reserve = derive[:n].max() + .002
            obstacle = volume.transform(np.c_[rr[k], tt[k]])
            borne = min(borne, boitier.min_gap(obstacle, borne+reserve+.001) - reserve)
            k += n
    return float(np.floor(borne*100)/100)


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
    corps_biellette = modele.body("stewart_link_rod_2").id
    biellette = [g for g in obstacles if modele.geom_bodyid[g] == corps_biellette]
    if not biellette:
        raise ValueError("Maillage de la biellette nº 2 introuvable")
    complet = dict(q2, points_mm=q2["points_mm"] + q2["raccord_ext_mm"])
    jeu_biellette = {}
    boitier_biellette = {}
    jeux_mobiles = {}
    for nom in ("cycle_pollen.npz", "atelier/emotions/mouvements-pollen.npz"):
        with np.load(ICI.parent/"simulation"/nom) as archive:
            for phase in archive.files:
                if not phase.startswith("cable_"):
                    if phase in ("descente", "levee"):
                        boitier_biellette[phase] = jeu_boitier_biellette(modele, archive[phase], biellette)
                        jeu_biellette[phase] = affiner(modele, archive[phase], biellette, complet)
                    jeux_mobiles[phase] = affiner(modele, archive[phase], obstacles, raccord)
    return {"distance_repere_mm": REPERE_MM, "jeu_jusqu_au_repere_mm": repere,
            "longueur_de_raccord_mm": round(float(np.linalg.norm(np.diff(points,axis=0),axis=1).sum()),2),
            "jeu_autres_maillages_au_neutre_borne_mm": min(autres.values(), default=6.),
            "jeu_autres_fils_au_neutre_borne_mm": float(np.floor(inter.min(initial=6.)*100)/100),
            "jeu_gaine_cycle_gestes_mm": raccord["jeu_gaine_cycle_gestes_mm"],
            "q2_vers_biellette_2_mm": jeu_biellette,
            "boitier_vers_biellette_2_mm": boitier_biellette,
            "jeu_mobiles_par_mouvement_mm": jeux_mobiles}

def verifier_sortie_usb(traces, modele, nuages):
    """Contrôler le fil à sa sortie latérale du surmoulage USB-C coudé."""
    usb = next(t for t in traces if t["vers"] == "USB Servo")
    points = [usb["points_mm"][-1], *usb["raccord_usb_mm"]]
    if not np.allclose(points[-1], SORTIES["USB Servo"], atol=.001, rtol=0):
        raise ValueError("Le fil USB doit rejoindre le flanc de la fiche coudée.")
    raccord = dict(usb, points_mm=points)
    d = mj.MjData(modele)
    mj.mj_forward(modele, d)
    fixes = mesurer_sur_maillages(modele, d, raccord)["par_piece_mm"]
    del fixes["fiche_usb_servo"]  # Contact voulu avec son propre surmoulage.
    mesurer_jeux([raccord], nuages)
    complet = [dict(t, points_mm=t["points_mm"] + t.get("raccord_ext_mm", []) + t.get("raccord_usb_mm", [])) for t in traces]
    p, ids, rayons = vecteurs(complet)
    i, j = segments_proches(p, ids, rayons, complet, SORTIES, 5.)
    jeu_fils = jeu_segments(p, i, j, rayons)[0].min()
    mobiles = [g for g in range(1, modele.ngeom) if modele.geom_dataid[g] >= 0
               and (modele.geom(g).name or modele.mesh(modele.geom_dataid[g]).name)
               in ("stewart_link_rod", "stewart_link_ball", "stewart_link_ball__2",
                   "mp01062_stewart_arm_3", "dc15_a01_horn_dummy", "neck_reference_3dprint")]
    if len(mobiles) != 34:
        raise ValueError("Vérifier les obstacles mobiles pour le raccord USB.")
    with np.load(ICI.parent/"simulation/cycle_pollen.npz") as cycle:
        jeux = {phase: affiner(modele, cycle[phase], mobiles, raccord) for phase in ("descente", "levee")}
    return {"raccord_vers_fixes_mm": min(fixes.values()), "raccord_vers_mobiles_mm": jeux,
            "raccord_vers_gaine_mm": raccord["jeu_gaine_cycle_gestes_mm"],
            "toutes_branches_avec_raccords_mm": float(np.floor(jeu_fils*100)/100)}
