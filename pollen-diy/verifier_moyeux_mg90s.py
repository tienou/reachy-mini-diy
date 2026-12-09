"""Vérifier les deux moyeux imprimables dans le repère du rotor, en millimètres."""
import argparse
import json
from zipfile import ZipFile
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np

from cao import boite, cyl
from verifier import ICI, mj, geometrie, monde, solide, verifier
from moyeux_mg90s import equiper_xml, DOSSIER

INTERFACE = "antenna_interface_3dprint"
CAP = "antenna_body_3dprint"
HORN = "palonnier_court_antenne"
VIS = "visserie_moyeu_antenne"


def charger(scene):
    modele = mj.MjModel.from_xml_path(str(ICI / scene))
    donnees = mj.MjData(modele)
    mj.mj_forward(modele, donnees)
    return modele, donnees


def formes(modele, donnees, cote):
    rotor = modele.joint(cote + "_antenna").bodyid.item()
    tete = modele.body_parentid[rotor]
    resultat = {}
    for g in range(modele.ngeom):
        if modele.geom_bodyid[g] not in (rotor, tete) or modele.geom_group[g] == 3:
            continue
        if modele.geom_dataid[g] < 0:
            continue
        nom = modele.geom(g).name or modele.mesh(modele.geom_dataid[g]).name
        v, f = geometrie(modele, g)
        repere = donnees.xmat[rotor].reshape(3, 3)
        resultat[nom] = solide((monde(donnees, g, v) - 1000 * donnees.xpos[rotor]) @ repere, f)
    return resultat


def verifier_cote(cote, ancien, nouveau):
    avant = formes(*ancien, cote)
    pieces = formes(*nouveau, cote)
    moteur = pieces["mg90s_antenna_" + cote]
    # Les plans du gabarit MG90S séparent l'arbre (Z 1,80 à 4,80)
    # et le carter. L'engrènement sur l'arbre est une liaison intentionnelle.
    carter = moteur ^ boite([-30, -30, 4.79999], [30, 30, 40])
    axe = moteur - carter
    dummy = avant["dc15_a01_horn_dummy"]
    assert "dc15_a01_horn_dummy" not in pieces
    resultat = {"interference_ancienne_mm3": {
        "carter": round((dummy ^ carter).volume(), 3),
        "arbre": round((dummy ^ axe).volume(), 3)}}
    mobiles = [INTERFACE, HORN, VIS, CAP]
    for i, nom in enumerate(mobiles):
        for autre in mobiles[:i]:
            volume = abs((pieces[nom] ^ pieces[autre]).volume())
            if volume > .001:
                raise ValueError(f"{cote} : {nom}/{autre} : {volume} mm³")
    # Les cylindres circonscrits, construits depuis les sommets de chaque
    # composant, couvrent toutes les orientations de la pièce autour de Z.
    # Pour le capot et les éléments étagés, les bandes évitent de remplir
    # un angle qui n'existe pas dans la pièce réelle.
    fixes = {
        "carter": carter, "support": pieces["antenna_holder_" + cote[0] + "_3dprint"],
        "arriere_tete": pieces["head_back_3dprint"], "avant_tete": pieces["head_front_3dprint"]
    }
    jeux = {}
    for nom in mobiles:
        piece = pieces[nom]
        bandes = []
        zmin, zmax = np.array(piece.bounding_box())[[2, 5]]
        for z in np.arange(zmin - .001, zmax, .5):
            partie = piece ^ boite([-20, -20, z], [20, 20, z + .5])
            if partie.is_empty() or partie.volume() < 1e-10:
                continue
            sommets = partie.to_mesh64().vert_properties[:, :3]
            rayon = np.linalg.norm(sommets[:, :2], axis=1).max()
            # Le cercle polygonal doit contenir le cercle exact.
            bandes.append(cyl(0, 0, (rayon + .0001) / np.cos(np.pi / 72),
                              sommets[:, 2].min() - .0001, sommets[:, 2].max() + .0001))
        assert bandes
        jeux[nom] = {}
        for cle, fixe in fixes.items():
            jeu = min(b.min_gap(fixe, 10) for b in bandes)
            if jeu <= .001:
                raise ValueError(f"{cote} : enveloppe de {nom} contre {cle}")
            jeux[nom][cle] = float(np.floor(jeu * 1000) / 1000)
    # L'arbre est coaxial. Pour chaque composant connexe, majorer son
    # rayon et minorer celui de la pièce avec sa boîte : le jeu radial et
    # le jeu axial sont invariants lors de la rotation autour de Z.
    sommets_axe = axe.to_mesh64().vert_properties[:, :3]
    rayon_axe = np.linalg.norm(sommets_axe[:, :2], axis=1).max()
    z_axe = sommets_axe[:, 2].min()
    assert 2.39 < rayon_axe < 2.41
    for nom in (INTERFACE, VIS, CAP):
        bornes = []
        for element in pieces[nom].decompose():
            xmin, ymin, _, xmax, ymax, zmax = element.bounding_box()
            distance_xy = np.hypot(max(0, xmin, -xmax), max(0, ymin, -ymax))
            bornes.append(max(distance_xy - rayon_axe, z_axe - zmax))
        borne = min(bornes)
        assert borne > 0, (cote, nom, borne)
        jeux[nom]["arbre"] = float(np.floor(borne * 1000) / 1000)
    # Le logement de coque est la paire serrée. Échantillonner le vrai capot
    # au pas de 1° et retirer le déplacement maximal entre deux échantillons.
    cap = pieces[CAP]
    rayon = np.linalg.norm(cap.to_mesh64().vert_properties[:, :2], axis=1).max()
    signe = 1 if cote == "left" else -1
    minimum = min(cap.rotate((0, 0, signe * a)).min_gap(fixes["arriere_tete"], 2)
                  for a in range(181))
    borne = minimum - 2 * rayon * np.sin(np.deg2rad(.25))
    jeux[CAP]["arriere_tete"] = max(jeux[CAP]["arriere_tete"], float(np.floor(1000 * borne) / 1000))
    resultat["bornes_jeu_mm_plafond_10"] = jeux
    return resultat


def cycle_six():
    # L'archive est le témoin d'origine des études d'empilage. Lui appliquer
    # les mêmes pièces que dans l'Atelier, dans une copie de travail distincte.
    source = ICI / "etudes/henge-sous-roulement/rotation-dans-alesage/flanc-moteur/fixations/scene-base.zip"
    sortie = ICI.parent / "build" / "cycle-moyeux-mg90s"
    sortie.mkdir(parents=True, exist_ok=True)
    with ZipFile(source) as archive:
        for entree in archive.infolist():
            if Path(entree.filename).name != entree.filename:
                raise ValueError(entree.filename)
            if entree.filename != "cycle.npz":
                (sortie / entree.filename).write_bytes(archive.read(entree))
    xml = ET.parse(sortie / "robot.xml")
    equiper_xml(xml, DOSSIER)
    xml.write(sortie / "robot.xml", encoding="utf-8", xml_declaration=True)
    poses, repos, bilan = [], [], {}
    modele, _, _ = verifier(poses, True, str(sortie / "scene.xml"), bilan, repos, pose_video=True)
    for n in range(1, 7):
        assert modele.geom(f"S{n}_adaptateur").id >= 0
    assert bilan["repos_sans_couple"]["releves_avec_quatre_zones"] == 120
    assert bilan["reveil_corrige"]["translation_mm"] < 1 and bilan["avertissements"] == 0
    return bilan


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cycle-six", action="store_true")
    args = parser.parse_args()
    if args.cycle_six:
        print(json.dumps(cycle_six(), indent=2))
        raise SystemExit(0)
    ancien = charger("scene-emboitement-options.xml")
    nouveau = charger("scene-fixations-options.xml")
    fichier = ICI / "pieces/fixations" / (INTERFACE + ".stl")
    assert fichier.read_bytes() == (ICI.parent / "impression-mm/communes" / fichier.name).read_bytes()
    rapport = {c: verifier_cote(c, ancien, nouveau) for c in ("left", "right")}
    print(json.dumps(rapport, indent=2))
