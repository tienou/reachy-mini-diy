"""Archiver l'étude des six biellettes avec les STL contrôlés et les mesures brutes."""
import argparse
import json
from pathlib import Path
from io import BytesIO
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from six_biellettes import CAO, exporter
from poche_dht import lire_stl


def archiver(dossier, destination):
    ici = Path(__file__).resolve().parent
    depot = CAO.parent
    phases = ("descente", "repos", "reveil")
    rapport = {}
    for phase in phases:
        jeux = {}
        groupes = list(dossier.glob(f"jeux-{phase}-*.json"))
        numeros = [int(i) for f in groupes for i in f.stem.split("-")[2:]]
        if sorted(numeros) != list(range(1, 7)):
            raise ValueError(f"{phase} : les six branches doivent être contrôlées exactement une fois")
        for f in groupes:
            jeux.update(json.loads(f.read_bytes()))
        rapport[phase] = dict(adaptateurs=jeux, biellettes={}, cordons={})
        for i in range(1, 7):
            rapport[phase]["biellettes"][i] = json.loads((dossier/f"biellette-{phase}-{i}.json").read_bytes())
            autres = json.loads((dossier/f"cordons-{phase}-{i}.json").read_bytes())
            if len(autres) != 34:
                raise ValueError(f"S{i} : 34 cordons attendus en plus du DHT22")
            rapport[phase]["cordons"][i] = autres
    for nom in ("cycle", "chanfrein"):
        rapport[nom] = json.loads((dossier/(nom+".json")).read_bytes())
    for nom in ("calibres-fiche-usb", "hp-deplace-controle", "profil-hp-repos", "couronne-hp-repos"):
        essai = dossier/(nom+".json")
        if essai.is_file():
            rapport[nom] = json.loads(essai.read_bytes())
    for i in (5, 6):
        if (dossier/"S2_adaptateur.stl").read_bytes() != (dossier/f"S{i}_adaptateur.stl").read_bytes():
            raise ValueError("Écart entre les trois adaptateurs prévus identiques")
    rapport["statut"] = "Prototype d'essai, achat du lot complet en attente"
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = dossier/"stl-impression"
    tmp.mkdir(exist_ok=True)
    with BytesIO() as archive:
        with ZipFile(archive, "w", ZIP_DEFLATED) as z:
            z.write(ici/"lot-six/README.md", "LIRE-AVANT-IMPRESSION.md")
            z.writestr("mesures.json", json.dumps(rapport, ensure_ascii=False, indent=2)+"\n")
            for i, nom in [(1,"S1"), (2,"S2-S5-S6"), (3,"S3"), (4,"S4")]:
                bras = lire_stl(dossier/f"S{i}_adaptateur.stl")
                if len(bras.decompose()) != 1 or bras.volume() <= 0:
                    raise ValueError(f"STL S{i} déconnecté")
                fichier = tmp/f"adaptateur-{nom}-40mm.stl"
                exporter(fichier, bras.translate((0, 0, -bras.bounding_box()[2])))
                relu = lire_stl(fichier)
                if abs(relu.volume()-bras.volume()) > .01:
                    raise ValueError(f"Écart de volume après export de S{i}")
                z.write(fichier, "STL-essai/"+fichier.name)
            z.write(dossier/"platine-chanfrein-S4.stl", "STL-essai/platine-chanfrein-S4.stl")
            for nom in ("NOTICE","LICENSE","licenses/CC-BY-NC-SA-4.0.txt"):
                z.write(depot/nom, nom)
        with ZipFile(archive) as z:
            if z.testzip() is not None or len([n for n in z.namelist() if n.endswith(".stl")]) != 5:
                raise ValueError("Archive incomplète")
        en_cours = destination.with_suffix(f".{uuid4().hex}.tmp")
        en_cours.write_bytes(archive.getvalue())
        en_cours.replace(destination)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dossier", type=Path)
    cli.add_argument("zip", type=Path)
    args = cli.parse_args()
    archiver(args.dossier.resolve(), args.zip.resolve())
