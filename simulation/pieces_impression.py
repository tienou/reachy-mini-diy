"""Inventaire partagé avec le ZIP et la vue des pièces. Échelles vers les mm."""
import xml.etree.ElementTree as ET


def inventaire(cad):
    modele = ET.parse(cad / "reachy_pollen_fixations-options.xml")
    utilises = {g.get("mesh") for g in modele.findall(".//worldbody//geom")}
    candidats = {}
    explicites = {"couvercle_DHT", "cassette_nfc", "monture_lunettes_chanfreinee",
                  "pastille_antenne_repli", "chapeau_bride", "cartouche-usbc-pd",
                  "bride-cartouche-pd", "insert-jack-35-m6"}
    for el in modele.findall("asset/mesh[@file]"):
        path = (cad / el.attrib["file"]).resolve()
        if el.attrib["name"] not in utilises or "collider" in path.stem:
            continue
        if path.stem in explicites or "3dprint" in path.stem or path.stem.endswith("-equipe") or path.stem.startswith(("patte-hp-", "platine-amovible-fusible-")):
            scale = {float(v) for v in el.get("scale", "1 1 1").split()}
            if len(scale) != 1:
                raise ValueError(f"Échelle anisotrope dans {path}")
            candidats[path] = 1000 * scale.pop()
    for path in ("pieces/platine/cou_avec_selle.stl","pieces/fixations/obturateur-jack-35.stl","pieces/fixations/obturateur-voyant.stl","pieces/fixations/essai-facade-arriere.stl","pieces/fixations/jauge-phonocar-36x14.stl"):
        candidats[cad / path] = 1.
    return candidats
