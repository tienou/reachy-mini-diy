"""Assembler le ZIP public en conservant les chemins des STL des versions précédentes."""
from pathlib import Path
import argparse
import os
import subprocess
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
PIECES = Path("pollen-diy/etudes/henge-sous-roulement/rotation-dans-alesage/flanc-moteur/fixations/pieces")
EMPILAGE = Path("impression-mm/communes/empilage")
RESSOURCES = (
    "impression-mm", "docs/imprimabilite", "NOTICE", "LICENSE",
    "licenses/CC-BY-NC-SA-4.0.txt", "licenses/Varshil.md",
    "pollen-diy/etudes/bras-s3/montage-S3-60deg.png",
)

def construire(sortie):
    # Ne pas distribuer les caches ni les essais locaux du trancheur.
    listing = subprocess.check_output(["git", "ls-files", "-z", "--", *RESSOURCES], cwd=ROOT)
    chemins = (Path(p.decode()) for p in listing.split(b"\0") if p)
    fichiers = {p: p for p in chemins if p.suffix != ".py"}
    kit_k = Path("impression-mm/biellettes-aliexpress/prototype-chapes-K")
    for ancien in ("jupe-supports-K.stl", "bague-inferieure-HP-K.stl"):
        fichiers.pop(kit_k / "coque-prototype" / ancien, None)
    for nom in ("coque-prototype/support-antenne-gauche.stl", "coque-prototype/support-antenne-droit.stl",
                "coque-prototype/jupe-collage-K.stl", "coque-prototype/bague-collage-45-K.stl",
                "coque-prototype/Pied-rehausse-19mm.stl", "controle-jupe-cordons-125.json"):
        fichiers[kit_k / nom] = kit_k / nom
    fichiers[Path("LIRE-AVANT-IMPRESSION.md")] = Path("impression-mm/BIELLETTES-POLLEN-NON-FONCTIONNEL.md")
    for stl in ("Bride-HP-imprimer-3.stl", "Jupe-supports-Pi-Servo-HP.stl", "Plateau-guides-lacet.stl"):
        fichiers[EMPILAGE / stl] = PIECES / stl
    sortie.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=sortie.parent, suffix=".zip", delete=False) as fichier:
        temporaire = Path(fichier.name)
    try:
        with ZipFile(temporaire, "w", ZIP_DEFLATED) as archive:
            for chemin, source in sorted(fichiers.items()):
                archive.write(ROOT / source, chemin.as_posix())
        with ZipFile(temporaire) as archive:
            if archive.testzip() is not None:
                raise ValueError("Échec du contrôle du ZIP des STL")
        os.replace(temporaire, sortie)
    finally:
        temporaire.unlink(missing_ok=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sortie", type=Path)
    construire(parser.parse_args().sortie)
