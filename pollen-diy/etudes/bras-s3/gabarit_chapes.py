"""Gabarit de banc pour l'entraxe entre billes, cotes en mm."""
from pathlib import Path
import sys

CAO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CAO))
from cao import M, cyl, exporter

ENTRAXE = 85
if __name__ == "__main__":
    corps = M.batch_hull([cyl(x, 0, 5, 0, 3) for x in (0, ENTRAXE)])
    for x in (0, ENTRAXE):
        corps -= cyl(x, 0, 1.6, -1, 4)
    exporter(CAO.parent / "impression-mm/biellettes-aliexpress/gabarit-entraxe-85mm.stl", corps)
