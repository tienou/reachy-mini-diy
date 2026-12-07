"""Angle minimal requis aux six billes inférieures, sur le cycle MuJoCo de référence."""
from pathlib import Path
import json

import mujoco as mj
import numpy as np

from adapter import BASE, SORTIE, VARIANTE_S3

def mesurer():
    scene = SORTIE.with_name(f"{SORTIE.name}-{VARIANTE_S3}") / "scene.xml"
    modele = mj.MjModel.from_xml_path(str(scene))
    etat = mj.MjData(modele)
    maxima = {}
    for phase, poses in np.load(BASE / "cycle.npz").items():
        angles = []
        for q in poses:
            etat.qpos[:] = q
            mj.mj_kinematics(modele, etat)
            par_branche = []
            for n in range(1, 7):
                suffixe = "" if n == 1 else f"_{n}"
                bras = etat.body("dc15_a01_horn_dummy" + suffixe)
                bas = etat.body("stewart_link_rod" + suffixe).xpos
                haut = etat.site(f"closing_{n}_1").xpos if n < 6 else etat.body("xl_330").xpos
                direction = haut - bas
                distance = np.linalg.norm(direction)
                if abs(distance * 1000 - 85) > 0.02:
                    raise ValueError(f"Vérifier l’entraxe de la branche {n}")
                axe_vis = bras.xmat.reshape(3, 3)[:, 2]
                sinus = abs(axe_vis @ direction) / distance
                par_branche.append(np.degrees(np.arcsin(np.clip(sinus, 0, 1))))
            angles.append(par_branche)
        maxima[phase] = {"poses": len(poses), "angle_mini_requis_par_branche_deg":
                         np.round(np.max(angles, axis=0), 2).tolist()}
    return maxima

if __name__ == "__main__":
    sortie = Path(__file__).with_name("debattement-chapes.json")
    sortie.write_text(json.dumps(mesurer(), indent=2) + "\n", encoding="utf-8")
