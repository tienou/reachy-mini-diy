"""Bras S1 effilé d'après MP01062, avec le palonnier et la visserie du S1 droit."""
from adapter import cyl, hexagone
from simplifier_s1 import ORIGINE, RECUL_MM, bas, essai


DEST = ORIGINE.parent / "s1-pollen-moyeu-renforce"


def bras_effile(angle=15):
    # La racine reprend les trois perçages et les fraisures du palonnier double.
    embase = cyl(0, 0, 6.7, 2.50, 4.80)
    epaule = cyl(10, 0, 5.3, 2.50, 4.80)
    lame = cyl(27, 0, 4.5, 0.0, 3.2)
    # Le logement de 5,85 mm sur plats laisse environ 1,07 mm de PLA aux six sommets.
    siege = cyl(40, 0, 4.45, -1.3, .95).translate((0, 0, -RECUL_MM))
    portee = cyl(40, 0, 2.25, 1.4, 2).translate((0, 0, -RECUL_MM))
    sections = (embase, epaule, lame, siege, portee)
    profil = bas.union(bas.M.batch_hull([a, b]) for a, b in zip(sections, sections[1:]))
    # 1,5 mm de bord au droit de la tête fraisée extérieure de rayon 2 mm.
    oreilles = bas.M.batch_hull([cyl(-5.5, 0, 3.5, 2.5, 4.8), cyl(5.5, 0, 2.8, 2.5, 4.8)])
    bras = profil + oreilles.rotate((0, 0, angle))
    bras -= cyl(0, 0, 2.75, -1, 8)
    for x in (-5.5, 5.5):
        fraisure = bas.M.cylinder(1, 1, 2, 72).translate((x, 0, 3.8))
        bras -= (cyl(x, 0, 1.1, -3, 8) + fraisure).rotate((0, 0, angle))
    bras -= bas.boite([-12, -14, -8], [8.22, 14, 2.5])
    poche = hexagone(40, 5.85, -5, .5) + cyl(40, 0, 1.6, .4, 8)
    return bras - poche.translate((0, 0, -RECUL_MM))


if __name__ == "__main__":
    essai(DEST, bras_effile())
