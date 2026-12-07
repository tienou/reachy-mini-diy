"""Recalculer le trajet du faisceau de 9 mm dans la coque équipée."""
import json
from faisceau import mesurer
from verifier import ICI, mj
import numpy as np


def mesurer_trajets():
    modele = mj.MjModel.from_xml_path(str(ICI/"scene-fixations-options.xml"))
    rapports = {}
    for nom in ("cycle_pollen.npz", "atelier/emotions/mouvements-pollen.npz"):
        with np.load(ICI.parent/"simulation"/nom) as archive:
            for geste in archive.files:
                if geste.startswith("cable_"):
                    continue
                poses = archive[geste]
                valeurs = mesurer(modele, poses, cartes=True)
                rapports[geste] = valeurs
                print(geste, len(poses), valeurs["jeu_tiges_mm"], flush=True)
    return rapports


if __name__ == "__main__":
    mesures = mesurer_trajets()
    (ICI/"mesures-faisceau-fixations.json").write_text(json.dumps(mesures, indent=2)+"\n", encoding="utf-8")
