"""Galbe du pied fixe de 21 mm, dans le repère du STL (millimètres)."""
from pathlib import Path
import shutil
import sys

import manifold3d as md
import numpy as np

CAD = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CAD))
from cao import boite, exporter

ASSETS = CAD / "pieces/atelier-k"
SOURCE = ASSETS / "8def1564f647-essai_8.stl"
SORTIE = ASSETS / "pied-galbe-21mm.stl"
IMPRESSION = CAD.parent / "impression-mm/communes/empilage/Pied-rehausse-21mm.stl"


def lire(path):
    data = path.read_bytes()
    facets = np.frombuffer(data, offset=84, dtype=[("n","<f4",3),("p","<f4",(3,3)),("a","<u2")])
    v, indices = np.unique(facets["p"].reshape(-1,3), axis=0, return_inverse=True)
    return md.Manifold(md.Mesh(v, indices.reshape(-1,3).astype("uint32")))


def construire(original):
    x_arriere, _, fond, _, _, haut = original.bounding_box()
    # Une seule courbe entre le fond plat et le bord supérieur d'origine.
    z = np.linspace(fond, haut, 49)
    t = (z - fond) / (haut - fond)
    rayon = 62.94 - 4.4 * (1 - t)**2
    exterieur = np.column_stack((rayon, z))
    volume = md.CrossSection([[(0, fond), *exterieur, (0, haut)]]).revolve(256)
    # Paroi de 2 mm dans la partie basse. La rampe intérieure rejoint la
    # paroi conique d'origine sous la jonction, avec moins de 45° de surplomb.
    cone = 56.04 + .466 * z
    interieur = np.where(z < .35, np.minimum(rayon - 2, 55.85 + .75 * (.35 - z)), cone - .35)
    paroi = md.CrossSection([[*exterieur, *np.column_stack((interieur, z))[::-1]]]).revolve(256)
    paroi = paroi.trim_by_plane((1,0,0), x_arriere + .015)
    # Laisser le passage des fiches, de la bascule et du voyant sur le méplat.
    # Les réserves portent uniquement sur la matière ajoutée à la coque.
    for y0, y1, z0, z1 in ((1.8,27.2,1.9,10.1),(-14.6,.3,.7,12.5),
                            (-28.3,-14.1,.5,10.1),(-34.1,-27.9,7.7,12.5)):
        paroi -= boite((-55,y0,z0),(-32,y1,z1))
    return ((original ^ volume) + paroi).simplify(.004)


if __name__ == "__main__":
    pied = construire(lire(SOURCE))
    exporter(SORTIE, pied)
    relu = lire(SORTIE)
    if relu.status() != md.Error.NoError or len(relu.decompose()) != 1:
        raise ValueError(f"STL du pied incorrect : {relu.status()}, {len(relu.decompose())} solides")
    shutil.copyfile(SORTIE, IMPRESSION)
