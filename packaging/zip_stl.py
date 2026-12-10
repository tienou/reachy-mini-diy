"""Préparer les STL du prototype Pollen et son assemblage MuJoCo autonome."""
import argparse
import struct
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0,str(ROOT / "simulation"))
from pieces_impression import inventaire

CAD = ROOT / "pollen-diy"
MODEL = CAD / "reachy_pollen_fixations-options.xml"


def en_mm(path, scale):
    """Les STL de référence Pollen sont en mètres. Le dossier impression est en mm."""
    data = bytearray(path.read_bytes())
    count = struct.unpack_from("<I", data, 80)[0]
    if len(data) != 84 + 50 * count:
        raise ValueError(f"STL binaire attendu dans {path}")
    if scale != 1:
        for i in range(count):
            offset = 84 + 50 * i + 12
            vertices = struct.unpack_from("<9f", data, offset)
            struct.pack_into("<9f", data, offset, *(v * scale for v in vertices))
    return data


def construire(sortie):
    modele = ET.parse(MODEL)
    fichiers = set(CAD.rglob("*.stl"))
    fichiers.update((CAD / el.attrib["file"]).resolve() for el in modele.findall("asset/mesh[@file]"))
    candidats = inventaire(CAD)
    fichiers.update([MODEL, CAD / "scene-fixations-options.xml", CAD / "mesures-fixations.json",
                     CAD / "montage-fixations.md", CAD / "mesures-passages-cycle.json", CAD / "mesures-emboitement.json", CAD / "schema-cablage.svg", CAD / "mesures-pf5.json",
                     CAD / "mesures-faisceau-fixations.json", CAD / "passages-branches.json", CAD / "mesures-fixations-mg90s.json",
                     CAD / "plan-passages.svg", CAD / "platine-pf5.png", CAD / "guides-contreplaque.png",
                     CAD / "clips-cordons-mg90s.png", CAD / "mesures-retenues-cablage.json", CAD / "mesures-clips-mg90s.json", CAD / "revue-guidage-cables.md",
                     CAD / "repli-dodo.md", CAD / "README.md",
                     CAD / "comparaison-fermeture.png", CAD / "repli-expressions.png",
                     ROOT / "NOTICE", ROOT / "LICENSE", ROOT / "licenses/CC-BY-NC-SA-4.0.txt", ROOT / "licenses/Varshil.md"])
    sortie.parent.mkdir(parents=True, exist_ok=True)
    temporaire = sortie.with_suffix(".tmp")
    with ZipFile(temporaire, "w", ZIP_DEFLATED) as archive:
        archive.write(ROOT / "impression-mm/BIELLETTES-POLLEN-NON-FONCTIONNEL.md", "LIRE-AVANT-IMPRESSION.md")
        archive.write(CAD / "montage-fixations.md", "montage-fixations.md")
        archive.write(ROOT / "docs/filament-impression.md", "filament-impression.md")
        archive.write(CAD / "schema-cablage.svg", "schema-cablage.svg")
        archive.write(CAD / "plan-passages.svg", "plan-passages.svg")
        archive.write(CAD / "platine-pf5.png", "platine-pf5.png")
        archive.write(CAD / "guides-contreplaque.png", "guides-contreplaque.png")
        archive.write(CAD / "clips-cordons-mg90s.png", "clips-cordons-mg90s.png")
        archive.write(CAD / "revue-guidage-cables.md", "revue-guidage-cables.md")
        archive.write(CAD / "mesures-clips-mg90s.json", "mesures-clips-mg90s.json")
        archive.write(CAD / "mesures-retenues-cablage.json", "mesures-retenues-cablage.json")
        for path in sorted(fichiers):
            archive.write(path, "assemblage/" + path.relative_to(ROOT).as_posix())
        variante = CAD / "pieces/fixations/contreplaque-sans-retenue-radar.stl"
        archive.write(variante, "variantes-mm/" + variante.name)
        for path, scale in sorted(candidats.items()):
            archive.writestr("impression-mm/" + path.name, en_mm(path, scale))
    with ZipFile(temporaire) as archive:
        if len(archive.namelist()) != len(set(archive.namelist())) or archive.testzip():
            raise ValueError("Échec du contrôle du ZIP")
    temporaire.replace(sortie)
    print(f"{sortie} : {len(candidats)} STL d'impression, {len(fichiers)} fichiers d'assemblage et de référence")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sortie", type=Path)
    construire(parser.parse_args().sortie)
