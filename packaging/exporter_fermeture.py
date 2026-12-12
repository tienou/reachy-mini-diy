"""Exporter les deux montages contrôlés et synchroniser le faisceau avec les poses."""
from pathlib import Path
import csv
import hashlib
import json
import shutil
import xml.etree.ElementTree as ET

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
CAD = RACINE / "pollen-diy"
LOT = RACINE / "impression-mm/fermeture-commune"
SORTIE = CAD / "atelier-commun"


def parcours(source, variante, cible):
    with np.load(source / "poses.npz") as phases, np.load(
            RACINE / "build/k9/assise" / variante / "courbes.npz") as cables:
        if not np.array_equal(np.concatenate(list(phases.values())), cables["poses"]):
            raise ValueError("Les trajectoires de la gaine et de la tête diffèrent")
        donnees = {}
        debut = 0
        for nom, poses in phases.items():
            lignes = cables["lines"][debut:debut + len(poses)]
            debut += len(poses)
            if nom == "expressions_atelier":
                continue
            if nom == "repos":
                # La lecture accélérée passe du dernier instant de descente à
                # l'équilibre sans reproduire deux minutes de simulation.
                donnees["descente"] = np.vstack((donnees["descente"], poses[-1]))
                donnees["cable_descente"] = np.concatenate(
                    (donnees["cable_descente"], lignes[-1:].astype("f") / 1000))
                continue
            if nom == "reveil":
                nom = "levee"
                poses = np.vstack((donnees["descente"][-1], poses))
                lignes = np.concatenate((lignes[:1], lignes))
                lignes[0] = donnees["cable_descente"][-1] * 1000
            elif nom != "descente":
                indices = np.rint(np.linspace(0, len(poses)//2-25, 53)).astype(int)
                poses, lignes = poses[indices], lignes[indices]
            donnees[nom] = poses
            donnees["cable_" + nom] = lignes.astype("f") / 1000
        np.savez_compressed(cible, **donnees)


def exporter(version, variante):
    dossier = LOT / "05-simulation" / version
    source = ET.parse(dossier / "robot.xml")
    ancien = ET.parse(CAD / "robot-compact-k.xml")
    tete = source.find(".//body[@name='xl_330']")
    torse = source.find(".//body[@name='body_down_3dprint']")
    for site in ancien.findall(".//body[@name='body_down_3dprint']/site"):
        if torse.find(f"site[@name='{site.get('name')}']") is None:
            torse.append(site)
    for geom in ancien.findall(".//body[@name='xl_330']/geom"):
        if geom.get("name") in {"lecteur_pn532", "antenne_nfc", "cassette_nfc",
                                 "coaxial_nfc", "liaison_grove_nfc"}:
            tete.append(geom)

    for geom in tete.findall("geom"):
        nom = geom.get("name", "")
        if nom.startswith("duo_"):
            couleur = ".045 .052 .066 1"
            if "verre" in nom:
                couleur = ".65 .82 .96 .08"
            elif "carte" in nom:
                couleur = ".012 .018 .024 1"
            elif "USB" in nom or "video" in nom:
                couleur = ".18 .21 .25 1"
            geom.set("rgba", couleur)

    utilises = {g.get("mesh") for g in source.findall(".//geom")}
    assets = source.find("asset")
    for asset in list(assets.findall("mesh[@file]")):
        if asset.get("name") not in utilises:
            assets.remove(asset)
            continue
        chemin = (dossier / asset.get("file")).resolve()
        if not chemin.is_relative_to(LOT):
            raise ValueError(chemin)
        relatif = chemin.relative_to(LOT)
        if relatif.parts[0] == "05-simulation":
            relatif = Path("geometrie") / chemin.name
        if asset.get("name", "").startswith("cale_") and variante == "P":
            cale = LOT / "03-Pollen-etude" / f"cale-S{asset.get('name')[-1]}.stl"
            if cale.read_bytes() != chemin.read_bytes():
                raise ValueError(cale)
            relatif = cale.relative_to(LOT)
        cible = SORTIE / relatif
        cible.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(chemin, cible)
        asset.set("file", relatif.as_posix())
    source.write(SORTIE / f"{version}.xml", encoding="utf-8")
    scene = ET.parse(dossier / "scene.xml")
    scene.find("include").set("file", f"{version}.xml")
    scene.write(SORTIE / f"scene-{version}.xml", encoding="utf-8")
    parcours(dossier, variante, SORTIE / f"{version}.npz")
    mesures = json.loads((dossier / "cycle.json").read_bytes())["cycle"]
    assert mesures["repos_sans_couple"]["releves_avec_quatre_zones"] == 120
    return mesures


def cablage():
    dossier = LOT / "04-cables"
    puissance = json.loads((dossier / "puissance.json").read_bytes())["trajets"]
    traces = {nom: np.asarray(courbe) for nom, (courbe, _) in puissance.items()}
    with np.load(dossier / "boucles-81-angles.npz") as tours:
        traces.update(dict(tours))
    np.savez_compressed(SORTIE / "puissance.npz", **traces)
    segments = {}
    with (dossier / "trajets-corps.csv").open(encoding="utf-8-sig") as src:
        lignes = csv.reader(src, delimiter=";")
        next(lignes)
        for nom, rayon, _, x, y, z in lignes:
            segments.setdefault(nom, [[],float(rayon)])[0].append([float(x),float(y),float(z)])
    for nom, branche in json.loads((dossier / "tete-hors-ecrans.json").read_bytes()).items():
        segments[nom] = [branche["trajet_local_mm"], branche["rayon_mm"]]
    (SORTIE / "segments.json").write_text(json.dumps(segments), encoding="utf-8")


if __name__ == "__main__":
    SORTIE.mkdir(exist_ok=True)
    essais = {nom: exporter(nom, code) for nom, code in (("AliExpress", "K"), ("Pollen", "P"))}
    cablage()
    for nom in ("Petit-oeil", "Grand-oeil", "Pont-x2", "Platine-camera"):
        shutil.copyfile(LOT / f"01-commun/{nom}.stl", SORTIE / f"01-commun/{nom}.stl")
    empreintes = json.loads((LOT / "STL.json").read_bytes())
    essais["galbe"] = {}
    for fichier in ("coque-haute.stl", "jupe.stl", "corps-bas-Q2.stl"):
        relatif = "01-commun/" + fichier
        sha = hashlib.sha256((SORTIE / relatif).read_bytes()).hexdigest()
        if sha != empreintes[relatif]:
            raise ValueError(f"Le maillage ne correspond pas au STL validé pour {fichier}")
        essais["galbe"][fichier] = sha
    essais["coque"] = essais["galbe"]["coque-haute.stl"]
    essais["pont"] = {}
    for fichier in ("facade-centrale.stl", "monture.stl", "Platine-camera.stl"):
        relatif = "01-commun/" + fichier
        sha = hashlib.sha256((SORTIE / relatif).read_bytes()).hexdigest()
        if sha != empreintes[relatif]:
            raise ValueError(f"Le pont de 10 mm ne correspond pas à {fichier}")
        if fichier == "monture.stl":
            for montage in ("Pollen", "AliExpress"):
                rapport = LOT / "05-simulation" / montage / "controle-cerclages.json"
                if sha != json.loads(rapport.read_bytes())["monture_sha256"]:
                    raise ValueError(f"Monture différente de celle testée en {montage}")
        essais["pont"][fichier] = sha
    (SORTIE / "mesures.json").write_text(json.dumps(essais, indent=2), encoding="utf-8")
