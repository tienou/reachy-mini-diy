"""Enveloppes des deux porte-fusibles précâblés du pied fixe K (mm)."""
import xml.etree.ElementTree as ET
import manifold3d as md
from pied_galbe import CAD, ASSETS
from cao import exporter


def troncon(x, y, z, rayon, longueur):
    return md.Manifold.cylinder(longueur, rayon, rayon, 128, center=True).rotate((90,0,0)).translate((x,y,z))


def configurer(robot):
    noms = ("F1-corps", "F1-fils", "F2-corps", "F2-fils")
    for i, nom in enumerate(noms, 9):
        robot.find(f"asset/mesh[@name='essai_{i}']").set("file", f"pieces/atelier-k/{nom}-4724.stl")


def produire():
    for nom,x,y,rayon_fil in (("F1",28,1,2.5),("F2",42,-1,2.8)):
        demi = 47.24/2
        # Conserver sept mm de départ rectiligne de chaque côté, même après
        # l'allongement du boîtier. Diamètre maxi appliqué sur toute la longueur.
        corps = troncon(x,y,-6.15,5.15,2*demi)
        fils = sum((troncon(x,y+s*(demi+3.5),-6.15,rayon_fil,7) for s in (-1,1)), md.Manifold())
        for cle, forme in (("corps",corps), ("fils",fils)):
            exporter(ASSETS/f"{nom}-{cle}-4724.stl", forme)


if __name__ == "__main__":
    produire()
    xml = CAD/"robot-compact-k.xml"
    robot = ET.parse(xml)
    configurer(robot)
    robot.write(xml,encoding="utf-8",xml_declaration=True)
