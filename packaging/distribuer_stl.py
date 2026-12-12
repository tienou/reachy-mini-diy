"""Assembler le kit de la version courante sans les anciens prototypes."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
LOT = Path("impression-mm/fermeture-commune")


def construire(sortie):
    manifeste = json.loads((ROOT / LOT / "STL.json").read_bytes())
    listing = subprocess.check_output(["git", "ls-files", "-z", "--", str(LOT)], cwd=ROOT)
    fichiers = {}
    for nom in listing.split(bytes(1)):
        if not nom:
            continue
        source = Path(nom.decode("utf-8"))
        chemin = source.relative_to(LOT)
        if chemin.parts[0] == "05-simulation":
            if chemin.suffix != ".json":
                continue
            chemin = Path("05-mesures", *chemin.parts[1:])
        fichiers[chemin.as_posix()] = ROOT / source
    if not manifeste or {n for n in fichiers if n.endswith(".stl")} != set(manifeste):
        raise ValueError("Liste de STL différente du manifeste")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=sortie.parent, suffix=".zip", delete=False) as fichier:
        temporaire = Path(fichier.name)
    try:
        with ZipFile(temporaire, "w", ZIP_DEFLATED) as archive:
            for chemin, source in sorted(fichiers.items()):
                archive.write(source, chemin)
        with ZipFile(temporaire) as archive:
            if archive.testzip() is not None:
                raise ValueError("Échec du contrôle du ZIP des STL")
            for nom, sha in manifeste.items():
                if hashlib.sha256(archive.read(nom)).hexdigest() != sha:
                    raise ValueError(f"STL incorrect dans le ZIP {nom}")
        os.replace(temporaire, sortie)
    finally:
        temporaire.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sortie", type=Path)
    construire(parser.parse_args().sortie)
