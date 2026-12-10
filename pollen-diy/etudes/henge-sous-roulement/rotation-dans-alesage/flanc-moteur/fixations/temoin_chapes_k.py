"""Découper dans le vrai cou la paire d'attaches S3/S4 pour l'essai sur table."""
import argparse
from base_etude import M, ROOT
from cao import boite, exporter
from poche_dht import lire_stl


def exporter_temoin(dossier):
    cou = lire_stl(dossier/"cou-avec-selle-K-incline.stl")
    section = cou ^ boite((-39,-20,-9),(-6,20,16))
    morceaux = sorted(section.decompose(),key=lambda s:s.volume(),reverse=True)
    if len(morceaux)>1 and morceaux[1].volume()>1:
        raise ValueError("Le témoin doit conserver les deux attaches dans la même pièce")
    section=morceaux[0]
    # Poser la face de coupe X=-6 sur le plateau ; les axes sont conservés.
    section=section.rotate((0,90,0))
    section=section.translate((0,0,-section.bounding_box()[2]))
    exporter(dossier/"temoin-haut-S3-S4.stl",section)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("tag")
    exporter_temoin(ROOT/"build/analyse-chapes-K"/cli.parse_args().tag)
