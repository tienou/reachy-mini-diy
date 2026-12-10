"""Rejouer les deux jeux de six biellettes contre l'empilage complet et le fil DHT22."""
import argparse
import xml.etree.ElementTree as ET

from base_etude import ROOT, sauver
from champ import CACHE
from controle import balayage
from verifier import mj, np, geometrie, solide, verifier


def construire_scene(variante, recul):
    """Scène de référence bêta 34 et enveloppes des chapes K."""
    robot = ET.parse(CACHE / "robot.xml")
    bras_commun = ROOT / "impression-mm/biellettes-pollen/compartiment-28mm/bras-commun-S1-S6-40mm.stl"
    if recul:
        from poche_dht import lire_stl
        from cao import exporter
        bras = lire_stl(bras_commun)
        # La portée du palonnier et celle de l'écrou restent planes. Une rampe
        # entre x=14 et 32 mm conserve toute la section et l'entraxe dans le plan.
        distal, moyeu = bras.split_by_plane((1, 0, 0), 14.)
        oeil, milieu = distal.split_by_plane((1, 0, 0), 32.)
        pente = milieu.transform([[1, 0, 0, 0], [0, 1, 0, 0], [-recul/18, 0, 1, 14*recul/18]])
        essai = moyeu + pente + oeil.translate((0, 0, -recul))
        assert len(essai.decompose()) == 1
        bras_commun = CACHE / f"essai-bras-recul-{recul}.stl"
        exporter(bras_commun, essai)
    for numero in range(1, 7):
        robot.find(f"./asset/mesh[@name='S{numero}_adaptateur']").set("file", bras_commun.as_posix())
    branches = []
    for numero in range(1, 7):
        suffixe = "" if numero == 1 else f"_{numero}"
        corps = robot.find(f".//body[@name='stewart_link_rod{suffixe}']")
        tige = corps.find("geom[@mesh='stewart_link_rod']")
        nom = f"bielle_{numero}"
        if variante == "pollen":
            tige.set("name", nom)
            branches.append(nom)
            continue
        # Le centre de la bielle de référence est à mi-distance des deux billes.
        direction = np.fromstring(tige.get("pos"), sep=" ") / .0425
        assert abs(np.linalg.norm(direction) - 1) < .0001
        assert corps.find("inertial") is not None
        corps.remove(tige)
        for part, debut, fin, rayon in (("bas", -5, 10, 5), ("tige", 10, 75, 1.5),
                                       ("haut", 75, 90, 5)):
            segment = f"{nom}_{part}"
            points = np.r_[debut * direction, fin * direction] / 1000
            ET.SubElement(corps, "geom", {"name": segment, "class": "visual",
                          "type": "cylinder", "mass": "0", "size": str(rayon / 1000),
                          "fromto": " ".join(map(str, points))})
            branches.append(segment)
    fichier = f"robot-{variante}-{recul}.xml"
    robot.write(CACHE / fichier, encoding="utf-8")
    scene = ET.parse(CACHE / "scene.xml")
    scene.find("include").set("file", fichier)
    chemin = CACHE / f"scene-{variante}-{recul}.xml"
    scene.write(chemin, encoding="utf-8")
    return chemin, branches


def mesurer(variante, recul, reference=False):
    corrige = variante == "pollen" and not reference and not recul
    if corrige:
        from controle_montage_pollen import scene_six_entretoises
        scene, branches = scene_six_entretoises()
    else:
        scene, branches = construire_scene(variante, recul)
    traces, repos, cycle = [], [], {}
    modele, _, _ = verifier(traces, True, str(scene), cycle, repos, pose_video=True)
    assert cycle["zones_min"] == 4 and cycle["avertissements"] == 0
    assert cycle["repos_sans_couple"]["releves_avec_quatre_zones"] == 120
    assert cycle["retour_mm"] < 1 and cycle["reveil_corrige"]["orientation_deg"] < 1
    obstacles = ["pi-axial", "servo2040_cablee", "makermind", "henge", "henge_connectique",
                 "couvercle_etage", "plateau_rotation_modifie", "bearing_6012zz",
                 "fil_option_dht22", "DHT22", "LD2450", "Pi-support", "Servo-support",
                 "HP-support", "Pi-vis", "Servo-vis", "HP-vis", "HP-clips"]
    # Inclure les carters et les six bras. La bille et sa vis forment un contact voulu.
    obstacles += [f"mg90s_stewart_{i}" for i in range(1, 7)]
    obstacles += [f"S{i}_adaptateur" for i in range(1, 7)]
    noms = branches + obstacles
    ids = [modele.geom(n).id for n in noms]
    formes = [solide(*geometrie(modele, i)) for i in ids]
    etat = mj.MjData(modele)
    debut, reveil = cycle["debut_descente"], cycle["debut_reveil"]
    phases = {}
    for phase, poses in (("descente", traces[debut:reveil-len(repos)+1]),
                         ("repos", repos), ("reveil", traces[reveil:])):
        rotations, positions = [], []
        for q in poses:
            etat.qpos[:] = q
            mj.mj_kinematics(modele, etat)
            rotations.append(etat.geom_xmat[ids].reshape(-1, 3, 3).copy())
            positions.append(1000 * etat.geom_xpos[ids])
        R, T = np.array(rotations), np.array(positions)
        proches = []
        for j, obstacle in enumerate(obstacles, start=len(branches)):
            inv = R[:, j].transpose(0, 2, 1)
            mobiles = list(enumerate(branches))
            if recul or corrige:
                # Contrôler aussi le bras modifié contre les cartes, les servos et les autres bras.
                mobiles.extend((k,n) for k,n in enumerate(noms)
                               if n.endswith("_adaptateur") and k != j
                               and (not obstacle.endswith("_adaptateur") or k < j))
            for i, branche in mobiles:
                rot = inv @ R[:, i]
                pos = (inv @ (T[:, i] - T[:, j])[:, :, None])[:, :, 0]
                res = balayage(formes[i], formes[j], rot, pos, np.array(formes[j].bounding_box()), 3.04)
                if res and res["min_borne_mm"] < 3:
                    proches.append(dict(piece=branche, obstacle=obstacle, **res))
        phases[phase] = {"poses":len(poses), "paires_sous_3mm":proches}
        print(phase, len(proches), flush=True)
    return {"variante":variante, "recul_essai_mm":recul, "cycle":cycle, "obstacles":obstacles, "phases":phases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variante", choices=("pollen", "aliexpress"))
    parser.add_argument("rapport")
    parser.add_argument("--recul", type=float, default=0, choices=(0, 2, 4))
    parser.add_argument("--reference-beta34", action="store_true", help="Rejouer les bras Pollen avant correction")
    args = parser.parse_args()
    sauver(args.rapport, mesurer(args.variante, args.recul, args.reference_beta34))
