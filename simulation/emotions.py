"""Adaptation des trajectoires Pollen au corps pivotant et aux biellettes de 105 mm."""
import json

import numpy as np

from gestes import HERE


CATALOGUE = json.loads((HERE / "atelier/emotions/catalogue.json").read_text(encoding="utf-8"))
EMOTIONS = {row["command"]: row["file"] for row in CATALOGUE}


def charger(commande, robot, corps, antennes, nu):
    fichier = HERE / "atelier" / "emotions" / (EMOTIONS[commande] + ".json")
    clip = json.loads(fichier.read_text(encoding="utf-8"))
    temps = np.array(clip["time"]) - clip["time"][0]
    positions = np.zeros((len(temps) + 1, nu))
    for i, frame in enumerate(clip["set_target_data"]):
        h = np.array(frame["head"])
        roulis, tangage, lacet = np.degrees([np.arctan2(h[2,1], h[2,2]), np.arcsin(-h[2,0]), np.arctan2(h[1,0], h[0,0])])
        positions[i, robot.ctrl] = robot.angles(.9*tangage, 2 + 180*h[2,3], 120*h[1,3], .22*lacet, .70*roulis)
        positions[i, corps] = .7*frame["body_yaw"] + np.radians(.48*lacet)
        # Le montage Varshil ouvre les antennes dans les sens opposés.
        positions[i, antennes] = np.clip(-np.array(frame["antennas"]), np.radians([-18,-82]), np.radians([82,18]))
    positions[-1, robot.ctrl] = robot.angles(0)
    return np.append(temps, temps[-1] + .55), positions
