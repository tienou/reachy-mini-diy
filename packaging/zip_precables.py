"""Assembler le ZIP d'impression avec les deux fusibles en ligne de 46 × Ø10 mm."""
import argparse
import json
from pathlib import Path
import tempfile
import zipfile
import sys
import xml.etree.ElementTree as ET

from zip_stl import ROOT, construire

ETUDE=ROOT/"pollen-diy/etudes/quarkzman"
sys.path.insert(0,str(ETUDE))
from controle_46 import verifier, traces_livrees
from platines_46 import SORTIE, maquettes, berceau, enveloppe, bride_pd, ICI, mj
from passage_branches import plan

PIECES=("body_foot_3dprint-equipe","body_turning_3dprint-equipe","bride-cartouche-pd","platine-amovible-fusible-F1","platine-amovible-fusible-F2")
GABARITS=("porte-fusible-lame-reserve","porte-fusible-servos-reserve")
ARCH="assemblage/pollen-diy/"

def notice(source):
    texte=source.decode("utf8").replace("le PF5 avec sa cartouche","le porte-fusible précâblé avec sa cartouche").replace("la platine PF5","la platine démontable")
    lines=[]
    for ligne in texte.splitlines():
        if ligne.startswith("4. Placer et isoler"):
            ligne=ligne.split("Chaque PF5")[0]+" Monter les deux cylindres sur leurs selles inclinées. F1 se place côté +Y et F2 côté −Y. Le point bas de F1 rejoint le module PD et celui de F2 rejoint Q2. Les points hauts rejoignent respectivement Q1 et le Henge. Visser chaque platine depuis le dessous du pied et passer un collier de 2,5 mm au milieu, entre les deux selles, sous leur liaison. Placer sa tête vers le flanc extérieur et présenter la platine avant de serrer."
        if "](platine-pf5.png)" in ligne:
            ligne="Le jeu minimal avec le roulement est de 3,21 mm sur les boîtiers et de 3,12 mm sur leurs fils. Le bord du plateau présente une échancrure côté F2. La bascule conserve sa position en façade et son fil sort côté intérieur par la gorge du pied. La bride USB-C dégage la sortie du module PD de 3,67 mm. Les calculs utilisent des fils de Ø3,1 mm et un cylindre fermé de Ø10 × 46 mm. Vérifier ces cotes sur les pièces reçues. Le collier doit pouvoir être libéré pour sortir le porte-fusible et accéder à la cartouche."
        if ligne.startswith("Les poses de sommeil"):
            ligne="Le cycle simulé et les distances sur la géométrie livrée figurent dans controle-46.json et dodo-reveil.json. L’essai réel reste à faire, en particulier le maintien sur les selles, la souplesse des fils et le dégagement sous les connecteurs."
        lines.append(ligne)
    return ("\n".join(lines)+"\n").encode("utf8")

def construire_variante(sortie):
    from cycle_platines import preparer
    # Refuser une archive dont les STL n'ont pas servi au dernier cycle.
    import hashlib
    empreinte=lambda: {n:hashlib.sha256((SORTIE/(n+".stl")).read_bytes()).hexdigest() for n in PIECES+GABARITS}
    reference=json.loads((SORTIE/"cycle-stl.json").read_text("utf8"))
    preparer()
    if reference!=empreinte():raise ValueError("Rejouer le cycle avec les maillages courants")
    verifier()
    cycle=json.loads((SORTIE/"dodo-reveil.json").read_text("utf8"))
    if cycle["repos_sans_couple"]["releves_avec_quatre_zones"]!=120 or cycle["avertissements"] or cycle["retour_mm"]>.2:raise ValueError("Cycle dodo/réveil non conforme")
    traces,_=traces_livrees()
    plan(traces,SORTIE/"plan-passages.svg")
    sortie.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT/"build") as dossier:
        travail=Path(dossier);base=travail/"origine.zip";cible=travail/"precables.zip"
        construire(base)
        corrections={}
        for nom in PIECES+GABARITS:
            data=(SORTIE/(nom+".stl")).read_bytes()
            corrections[ARCH+"pieces/fixations/"+nom+".stl"]=data
            if nom in PIECES:corrections["impression-mm/"+nom+".stl"]=data
        for nom in ("plan-passages.svg","controle-46.json","dodo-reveil.json"):
            corrections[ARCH+nom]=corrections[nom]=(SORTIE/nom).read_bytes()
        corrections[ARCH+"passages-branches.json"]=(SORTIE/"passages-branches.json").read_bytes()
        anciens={"platine-pf5.png","mesures-pf5.json"}
        with zipfile.ZipFile(base) as materiel, zipfile.ZipFile(cible,"w",zipfile.ZIP_DEFLATED) as z:
            for nom in materiel.namelist():
                fichier=Path(nom).name
                if fichier in anciens or nom in corrections:continue
                data=materiel.read(nom)
                if fichier in ("montage-fixations.md","LIRE-AVANT-IMPRESSION.md"):data=notice(data)
                if fichier=="schema-cablage.svg":data=data.replace(b"PF5",b"en ligne")
                if fichier=="revue-guidage-cables.md":
                    data=data.decode("utf8").replace("du Phonocar","du porte-fusible en ligne").encode("utf8")
                if fichier in ("mesures-passages-cycle.json","mesures-fixations.json","mesures-retenues-cablage.json","revue-guidage-cables.md"):
                    nom="reference-montage-precedent/"+nom
                z.writestr(nom,data)
            for nom,data in corrections.items():z.writestr(nom,data)
        with zipfile.ZipFile(cible) as z:
            if z.testzip() or len(z.namelist())!=len(set(z.namelist())):raise ValueError("Contrôle ZIP en échec")
            z.extractall(travail/"controle")
            for nom in PIECES:
                assert z.read("impression-mm/"+nom+".stl")==z.read(ARCH+"pieces/fixations/"+nom+".stl")
            modele=mj.MjModel.from_xml_path(str(travail/"controle"/ARCH/"scene-fixations-options.xml"))
            assert modele.nu==9
            assert json.loads(z.read(ARCH+"passages-branches.json"))==traces
            nb=len([n for n in z.namelist() if n.startswith("impression-mm/")])
        cible.replace(sortie)
        print(f"{nb} STL imprimables et assemblage MuJoCo vérifié dans {sortie}")
if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("sortie",type=Path)
    construire_variante(ap.parse_args().sortie)
