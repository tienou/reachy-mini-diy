"""Balayer les pièces articulées Pollen autour de l'électronique du corps."""
import argparse
import json
from pathlib import Path

import numpy as np

from levee import essayer
from verifier import geometrie, mj, solide, verifier

# Minima relevés avant la modification du passage du cou, au micron du rapport.
JEUX_AVANT_PASSAGE_MM = {"pi4_moyeux": 3.901, "hp_biellette_3": 3.920, "henge_palonnier": 3.530}


def jeux_deplacement(modele, poses):
    """Jeux de surface sur toutes les poses enregistrées, prises du Pi incluses."""
    d = mj.MjData(modele)
    mj.mj_forward(modele, d)
    torse = d.body("body_down_3dprint")
    mobiles = {}
    fixes = {}
    for i in range(modele.ngeom):
        nom = modele.geom(i).name
        if nom.startswith("pi4_") or nom in ("henge", "henge_connectique", "hp_5w_gabarit"):
            r = torse.xmat.reshape(3, 3).T
            pose = np.c_[r @ d.geom_xmat[i].reshape(3, 3), 1000 * r @ (d.geom_xpos[i] - torse.xpos)]
            fixes[nom] = solide(*geometrie(modele, i)).transform(pose)
        if modele.geom_dataid[i] < 0:
            continue
        nom_mesh = modele.mesh(modele.geom_dataid[i]).name
        if nom_mesh in ("dc15_a01_horn_dummy", "mp01062_stewart_arm_3", "stewart_link_rod"):
            mobiles[i] = (nom_mesh, solide(*geometrie(modele, i)))
    couples = []
    for i, (maillage, mobile) in mobiles.items():
        corps = modele.body(modele.geom_bodyid[i]).name
        if maillage == "dc15_a01_horn_dummy":
            noms = [nom for nom in fixes if nom.startswith("pi4_")]
            cle = "pi4_moyeux"
        elif maillage == "mp01062_stewart_arm_3":
            noms = ["henge", "henge_connectique"]
            cle = "henge_palonnier"
        elif corps == "stewart_link_rod_3":
            noms = ["hp_5w_gabarit"]
            cle = "hp_biellette_3"
        else:
            continue
        couples.append((i, mobile, [(fixes[n], np.array(fixes[n].bounding_box())) for n in noms], cle))
    minimum = dict.fromkeys(("pi4_moyeux", "henge_palonnier", "hp_biellette_3"), np.inf)
    for q in poses:
        d.qpos[:] = q
        mj.mj_kinematics(modele, d)
        r = torse.xmat.reshape(3, 3).T
        for i, mobile, obstacles, cle in couples:
            pose = np.c_[r @ d.geom_xmat[i].reshape(3, 3), 1000 * r @ (d.geom_xpos[i] - torse.xpos)]
            piece = mobile.transform(pose)
            b = np.array(piece.bounding_box())
            for obstacle, a in obstacles:
                limite = min(minimum[cle], 150.)
                if limite > 0 and np.maximum(a[:3] - b[3:], b[:3] - a[3:]).max() < limite:
                    minimum[cle] = min(limite, piece.min_gap(obstacle, limite))
    if not all(np.isfinite(list(minimum.values()))):
        raise ValueError("Une des trois paires mécaniques manque dans la scène")
    conforme = (minimum["pi4_moyeux"] > 0 and minimum["hp_biellette_3"] > 0
                and minimum["henge_palonnier"] >= 3.)
    jeux = {k: round(v, 3) for k, v in minimum.items()}
    return {"poses":len(poses), "jeu_minimum_mm":jeux, "trois_criteres_atteints":bool(conforme),
            "jeux_avant_passage_conserves":all(jeux[k] >= seuil for k, seuil in JEUX_AVANT_PASSAGE_MM.items())}


def mesurer_palonniers(modele, poses):
    donnees = mj.MjData(modele)
    mj.mj_forward(modele, donnees)
    torse = donnees.body("body_down_3dprint")
    electronique = {}
    mobiles = {}
    for i in range(modele.ngeom):
        nom = modele.geom(i).name
        if nom in ("henge", "henge_connectique", "servo2040_cablee", "fiches_jr",
                   "sortie_fils_jr", "sortie_bornier_servo", "fiche_usb_servo",
                   "hp_5w_gabarit") or nom.startswith("pi4_"):
            r = torse.xmat.reshape(3, 3).T
            pose = np.c_[r @ donnees.geom_xmat[i].reshape(3, 3),
                         1000 * r @ (donnees.geom_xpos[i] - torse.xpos)]
            electronique[nom] = solide(*geometrie(modele, i)).transform(pose)
        if modele.geom_dataid[i] >= 0:
            maillage = modele.mesh(modele.geom_dataid[i]).name
            if maillage in ("mp01062_stewart_arm_3", "stewart_link_ball",
                            "stewart_link_ball__2", "dc15_a01_horn_dummy"):
                mobiles[i] = (maillage, solide(*geometrie(modele, i)))
    resultats = {}
    for q in poses:
        donnees.qpos[:] = q
        mj.mj_kinematics(modele, donnees)
        r = torse.xmat.reshape(3, 3).T
        for i, (maillage, piece) in mobiles.items():
            pose = np.c_[r @ donnees.geom_xmat[i].reshape(3, 3),
                         1000 * r @ (donnees.geom_xpos[i] - torse.xpos)]
            mobile = piece.transform(pose)
            for nom, volume in electronique.items():
                cle = f"{maillage}/{nom}"
                valeurs = resultats.setdefault(cle, [50., 0.])
                # La limite basse reste positive pour distinguer une collision
                # actuelle d'une collision rencontrée à un instant précédent.
                distance = mobile.min_gap(volume, max(valeurs[0], .01))
                valeurs[0] = min(valeurs[0], distance)
                if distance < .005:
                    valeurs[1] = max(valeurs[1], abs((mobile ^ volume).volume()))
    return {cle: [round(v, 3) for v in mesure] for cle, mesure in resultats.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--options", action="store_true")
    parser.add_argument("--rapport", required=True, type=Path)
    args = parser.parse_args()
    trajet = []
    scene = "scene-platine-options.xml" if args.options else "scene-platine.xml"
    modele, eveil, dodo = verifier(trajet, True, scene, {})
    vertical = []
    essayer(modele, dodo, vertical)
    poses = [*trajet[::16], trajet[-1], eveil, dodo, *vertical[::6], vertical[-1]]
    mesures = mesurer_palonniers(modele, poses)
    args.rapport.write_text(json.dumps(dict(poses=len(poses), jeu_mm_intersection_mm3=mesures),
                                       indent=2) + "\n", encoding="utf8")
    raise SystemExit(0 if min(v[0] for v in mesures.values()) >= 3 else 1)
