"""Balayer les pièces articulées Pollen autour de l'électronique du corps."""
import argparse
import json
from pathlib import Path

import numpy as np

from levee import essayer
from verifier import geometrie, mj, solide, verifier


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
