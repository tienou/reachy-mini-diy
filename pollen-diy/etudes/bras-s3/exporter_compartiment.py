"""Exporter les surfaces du cycle de référence en pièces de montage en mm."""
import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from poche_dht import lire_stl
from seuil_compartiment import bas, nom_etage, neuf


ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "impression-mm/biellettes-pollen/compartiment-28mm"


def principal(objet):
    return max(objet.decompose(), key=lambda solide: solide.volume())


def ecrire(nom, solide):
    fichier = OUT / (nom + ".stl")
    bas.exporter(fichier, solide)
    retour = lire_stl(fichier)
    masses = [s.volume() for s in retour.decompose() if s.volume() > 0.001]
    if len(masses) != 1 or abs(retour.volume() - solide.volume()) > .1:
        raise ValueError(f"{nom} : la relecture du STL ne donne pas un seul solide")


def exporter():
    dossier = nom_etage(28)
    mesures = json.loads((dossier / "mecanique.json").read_bytes())
    fil = json.loads((dossier / "jeux-fil.json").read_bytes())
    lot = json.loads((dossier / "lot-equipe.json").read_bytes())
    assert mesures["cycle"]["repos_sans_couple"]["releves_avec_quatre_zones"] == 120
    for groupe in [*mesures["jeux"].values(), fil, *lot.values()]:
        for phase in neuf.PHASES:
            if any(m["min_borne_mm"] < 3 for m in groupe[phase].values()):
                raise ValueError(f"Jeu inférieur à 3 mm en phase {phase}")
    OUT.mkdir(parents=True, exist_ok=True)
    coque, fond, toit = [lire_stl(dossier / f"logement_{p}.stl") for p in
                         ("body_down_3dprint", "plancher_etage", "couvercle_etage")]
    # L'assemblage est l'union des volumes balayés. Les îlots de matière
    # isolés issus des réserves de mouvement ne font pas partie de la pièce.
    ensemble = principal(coque + fond + toit)
    # Séparation démontable dans la paroi de 2 mm. Le centrage est obtenu
    # par retrait de matière dans la paroi vérifiée, intérieur et extérieur.
    z = 2.
    section = ensemble.slice(z)
    bord = max(section.to_polygons(), key=lambda p: np.ptp(p[:,0]))
    import manifold3d as md
    centre = md.CrossSection([bord]).offset(-1.).extrude(4.).translate([0,0,z-1])
    libre = md.CrossSection([bord]).offset(-.75).extrude(4.).translate([0,0,z-1])
    dessous = bas.tranche(ensemble, -100, z)
    cheval = bas.tranche(ensemble, z, z+2.)
    corps = principal(dessous + (cheval ^ centre))
    couvercle = principal(bas.tranche(ensemble,z+2.,100) + (cheval-libre))
    ecrire("corps-inferieur-28mm-tablette-integree", corps)
    ecrire("couronne-superieure-couvercle-ajoure", couvercle)
    xml = ET.parse(dossier / "robot.xml")
    for ident, nom in [("body_top_3dprint","coque-haute-poche-interieure"),
                       *((f"S{i}_adaptateur", f"adaptateur-S{i}-40mm") for i in range(1,7))]:
        mesh = xml.find(f".//asset/mesh[@name='{ident}']")
        assert mesh.get("scale").split() == [".001"]*3 or all(float(n)==.001 for n in mesh.get("scale").split())
        shutil.copyfile(dossier / mesh.get("file"), OUT / (nom+".stl"))
    for fichier in ("fil-propose.json","plancher.json","choix.json","mecanique.json","jeux-fil.json","lot-equipe.json"):
        shutil.copyfile(dossier / fichier, OUT / fichier)


if __name__ == "__main__":
    exporter()
