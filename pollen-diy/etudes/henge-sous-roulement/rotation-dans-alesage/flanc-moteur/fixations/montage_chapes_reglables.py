"""Calage des six bielles M3 réglables entre deux billes espacées de 85 mm."""
import argparse
from itertools import combinations
import xml.etree.ElementTree as ET

import numpy as np
from scipy.optimize import brentq
from scipy.spatial.transform import Rotation

from base_etude import M, ROOT, sauver
from champ import CACHE
from controle_montage_pollen import mesurer, tester
from verifier import mj


def vecteur(element, attribut):
    return np.fromstring(element.get(attribut), sep=" ")


def saisir(element, attribut, valeurs):
    element.set(attribut, " ".join(f"{valeur:.13g}" for valeur in valeurs))


def rotation(element):
    return Rotation.from_quat(np.roll(vecteur(element, "quat"), -1))


def orienter(element, attitude):
    saisir(element, "quat", np.roll(attitude.as_quat(), 1))


def preparer(deport_bas, ecartement, recul=0):
    origine = CACHE / "analyse-chapes-K-recul-2.xml"
    scene = ET.parse(origine)
    inclusion = scene.find("include")
    robot = ET.parse(CACHE / inclusion.get("file"))
    if recul:
        from poche_dht import lire_stl
        from cao import exporter
        source = ROOT / "impression-mm/biellettes-aliexpress/essai-2mm/bras-MG90S-40mm-essai-unitaire.stl"
        forme = lire_stl(source)
        distal, moyeu = forme.split_by_plane((1, 0, 0), 16.)
        oeil, milieu = distal.split_by_plane((1, 0, 0), 32.)
        rampe = milieu.transform([[1, 0, 0, 0], [0, 1, 0, 0], [-recul/16, 0, 1, recul]])
        fini = moyeu + rampe + oeil.translate((0, 0, -recul))
        assert len(fini.decompose()) == 1 and abs(forme.volume()-fini.volume()) < .02
        # Dégagement autour du sommet du carter coaxial, R2,4 à Z0,7.
        # Le palonnier fourni garde ses deux fixations et le bras son raccord latéral.
        from cao import union
        altitudes = np.linspace(2.48,3.8,24)
        rayons = 2.4 + np.sqrt(np.maximum(0,3.13**2-(altitudes-.7)**2))
        fraises = [M.cylinder(z1-z0,r0,r1,96).translate((0,0,z0))
                   for z0,z1,r0,r1 in zip(altitudes[:-1],altitudes[1:],rayons[:-1],rayons[1:])]
        fini -= union(fraises)
        assert len(fini.decompose()) == 1
        fichier = CACHE / f"bras-K-reprofil-{recul:g}.stl"
        exporter(fichier, fini)
        for i in range(1, 7):
            robot.find(f"./asset/mesh[@name='S{i}_adaptateur']").set("file", fichier.name)
    modele = mj.MjModel.from_xml_path(str(origine))
    donnees = mj.MjData(modele)
    mj.mj_kinematics(modele, donnees)
    tete = robot.find(".//body[@name='xl_330']")
    tete_monde = Rotation.from_matrix(donnees.body("xl_330").xmat.reshape(3, 3))
    origine_tete = donnees.body("xl_330").xpos.copy()
    sites = [tete.find(f"site[@name='closing_{i}_2']") for i in range(1, 6)]
    ancrages = [vecteur(site, "pos") for site in sites] + [np.zeros(3)]
    segments, reglages = [], []
    for index, ancien in enumerate(ancrages):
        numero = index + 1
        paire = ancien - ancrages[index ^ 1]
        deplacement = ecartement / 1000 * paire / np.linalg.norm(paire)
        cible = ancien + deplacement
        suffixe = "" if numero == 1 else f"_{numero}"
        nom_bras = "dc15_a01_horn_dummy" + suffixe
        bras = robot.find(f".//body[@name='{nom_bras}']")
        rod = bras.find(f"body[@name='stewart_link_rod{suffixe}']")
        segments.extend(g.get("name") for g in rod.findall("geom") if g.get("name","").startswith("bielle_"))
        repere = donnees.body(nom_bras)
        axes = Rotation.from_matrix(repere.xmat.reshape(3, 3))
        haut_monde = origine_tete + tete_monde.apply(cible)
        haut = axes.inv().apply(haut_monde - repere.xpos)
        bas = vecteur(rod, "pos") + [0, 0, deport_bas / 1000]
        def tourner(angle):
            return Rotation.from_euler("z", angle, degrees=True)
        angle = brentq(lambda a: np.linalg.norm(haut - tourner(a).apply(bas)) - .085, -25, 25)
        calage = tourner(angle)
        axe_tige = haut - calage.apply(bas)
        bout = vecteur(rod.find(f"site[@name='closing_{numero}_1']"), "pos") if numero < 6 else vecteur(tete, "pos")
        alignement, _ = Rotation.align_vectors([axe_tige/.085], [rotation(rod).apply(bout / np.linalg.norm(bout))])
        nouvelle_rotation = calage.inv() * alignement * rotation(rod)
        orienter(bras, rotation(bras) * calage)
        saisir(rod, "pos", bas)
        orienter(rod, nouvelle_rotation)
        bille = bras.find("geom[@mesh='stewart_link_ball']")
        if bille is not None:
            saisir(bille, "pos", vecteur(bille, "pos") + [0, 0, deport_bas / 1000])
        if numero < 6:
            saisir(sites[index], "pos", cible)
        else:
            # La tête est l'enfant cinématique de S6. Maintenir sa pose absolue
            # en déplaçant son pivot, comme les cinq contraintes de fermeture.
            orientation_monde = axes * calage * nouvelle_rotation
            pied_tige = repere.xpos + axes.apply(calage.apply(bas))
            saisir(tete, "pos", orientation_monde.inv().apply(origine_tete - pied_tige))
            orienter(tete, orientation_monde.inv() * tete_monde)
            saisir(tete.find("joint[@name='passive_7']"), "pos", cible)
        reglages.append(dict(branche=numero, calage_deg=angle, translation_haute_mm=(deplacement*1000).tolist()))
    tag = f"chapes-reglables-bas-{deport_bas:g}-haut-{ecartement:g}" + (f"-bras-{recul:g}" if recul else "")
    robot.write(CACHE / (tag + "-robot.xml"), encoding="utf-8")
    inclusion.set("file", tag + "-robot.xml")
    chemin = CACHE / (tag + ".xml")
    scene.write(chemin, encoding="utf-8")
    assert len(segments) == 18
    resultat = ROOT / "build/analyse-chapes-K" / tag
    resultat.mkdir(parents=True, exist_ok=True)
    sauver(resultat / "calage.json", reglages)
    return chemin, segments, resultat


def analyser(bas, haut, reprendre=False, recul=0):
    scene, segments, dossier = preparer(bas, haut, recul)
    if not reprendre:
        tester(dossier, scene_preparee=(scene, segments))
    bras = [f"S{i}_adaptateur" for i in range(1, 7)]
    fixes = ["couvercle_etage", "fil_option_dht22", "makermind", "servo2040_cablee",
             "pi-axial", "henge", "henge_connectique", "HP-support", "Pi-support",
             "Servo-support", "plateau_rotation_modifie", "bearing_6012zz", "DHT22",
             "LD2450", *[f"mg90s_stewart_{i}" for i in range(1, 7)]]
    paires = [("bras-oeil", s, b) for s in segments for b in bras]
    paires += [("empilage", s, b) for s in segments + bras for b in fixes]
    paires += [("branches", a, b) for a, b in combinations(segments, 2) if a.split("_")[1] != b.split("_")[1]]
    paires += [("bras-bras", a, b) for a, b in combinations(bras, 2)]
    mesurer(scene, segments, dossier, paires=paires)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("deport_bas", type=float)
    cli.add_argument("ecartement_haut", type=float)
    cli.add_argument("--mesurer-traces", action="store_true", help="Mesurer les traces déjà enregistrées, même après un échec au repos.")
    cli.add_argument("--recul-bras", type=float, default=0)
    args = cli.parse_args()
    analyser(args.deport_bas, args.ecartement_haut, args.mesurer_traces, args.recul_bras)
