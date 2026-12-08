"""Rejouer directement le cycle avec les deux demi-coques sorties du ZIP."""
import os
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from exporter_compartiment import OUT
from seuil_compartiment import bas, fil, fils, neuf, nom_etage


def verifier():
    origine = nom_etage(28)
    dest = origine / "stl-distribues"
    dest.mkdir(exist_ok=True)
    noms = {"logement_body_down_3dprint": "corps-inferieur-28mm-tablette-integree",
            "logement_couvercle_etage": "couronne-superieure-couvercle-ajoure",
            "body_top_3dprint": "coque-haute-poche-interieure",
            **{f"S{i}_adaptateur": f"adaptateur-S{i}-40mm" for i in range(1,7)}}
    xml = ET.parse(origine / "robot.xml")
    for asset in xml.findall("./asset/*[@file]"):
        nom = asset.get("name")
        fichier = OUT / (noms[nom] + ".stl") if nom in noms else origine / asset.get("file")
        asset.set("file", Path(os.path.relpath(fichier, dest)).as_posix())
    torse = xml.find(".//body[@name='body_down_3dprint']")
    torse.remove(torse.find("geom[@name='plancher_etage']"))
    xml.write(dest / "robot.xml", encoding="utf-8")
    (dest / "scene.xml").write_bytes((origine / "scene.xml").read_bytes())
    poses, repos, bilan = [], [], {}
    bas.verifier(poses, True, str(dest / "scene.xml"), bilan, repos, pose_video=True)
    i, j = bilan["debut_descente"], bilan["debut_reveil"]
    np.savez(dest / "cycle-essai.npz", descente=poses[i:j], repos=repos, reveil=poses[j:])
    c = bas.charger(dest)
    controles = {}
    for nom in ("pi-axial", *bas.HENGE, "makermind", "servo2040_cablee", fil.FIL):
        cible = [g for g in c.geoms if c.names[g] in {bas.COQUE, "couvercle_etage"}]
        controles[nom] = c.measure(bas.fixe(c, nom), cible, 4.)
    verifier_jeux = [v["min_borne_mm"] for mesures in controles.values()
                     for phase in neuf.PHASES for v in mesures[phase].values()]
    # Certaines des surfaces de montage sont en contact intentionnel avec la coque
    # supérieure du corps. Les deux demi-coques du compartiment sont les cibles ici.
    resultat = dict(cycle=bilan, pieces=controles, minimum_mm=min(verifier_jeux))
    fils.enregistrer(dest / "controle-export.json", resultat)
    for nom,detail in controles.items():
        print(nom, [(ph, [(k,v["min_borne_mm"]) for k,v in m.items()]) for ph,m in detail.items()], flush=True)
    if min(verifier_jeux) < 3 or bilan["repos_sans_couple"]["releves_avec_quatre_zones"] != 120:
        raise ValueError("Échec du contrôle des STL distribués")


if __name__ == "__main__":
    verifier()
