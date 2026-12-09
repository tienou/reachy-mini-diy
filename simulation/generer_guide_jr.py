"""Exporter pour l’Atelier les géométries de l’étude de lacet et ses courbes en mm."""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ETUDE = ROOT / "pollen-diy/etudes/henge-sous-roulement/rotation-dans-alesage/flanc-moteur/fixations"
sys.path.insert(0, str(ETUDE))
from boucle import geometries, exporter, lire, points, nom

def generer():
    sortie = Path(__file__).with_name("guide-jr")
    sortie.mkdir(exist_ok=True)
    solides = geometries()
    for piece, geom in (("moteur", "mg90s_yaw"), ("roulement", "bearing_6012zz"),
                        ("palonnier", "palonnier_rotation")):
        exporter(sortie / (piece + ".stl"), solides[geom])
    # L'évidement est réalisé sur le haut du plateau. Son STL d'impression
    # est posé à z=0 ; les autres surfaces sont dans le repère du pied.
    altitude = solides["plateau_rotation_modifie"].bounding_box()[2]
    parametres = lire(ETUDE / "boucle-parametres.json")["JR"]
    trace = points("JR", parametres, np.deg2rad(np.arange(-90, 91)), n=40)
    np.savez_compressed(sortie / "lacet.npz", points_mm=trace.astype("float32"),
                        rayon_mm=nom["JR"][1], z_plateau_mm=altitude)

if __name__ == "__main__":
    generer()
