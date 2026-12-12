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
    for path in ("pieces/platine/cou_avec_selle.stl","pieces/fixations/obturateur-jack-35.stl","pieces/fixations/obturateur-voyant.stl","pieces/fixations/essai-facade-arriere.stl"):
        candidats[cad / path] = 1.
    return candidats


def pieces_compactes(cad):
    assets = ET.parse(cad / "robot-compact-k.xml").getroot().find("asset")
    return [(cad / assets.find(f"mesh[@name='{nom}']").get("file"), 1.)
            for nom in ("jupe_K_125", "bague_HP_K", "antenna_holder_l_3dprint", "antenna_holder_r_3dprint", "logement_body_down_3dprint", "essai_8")]


def montage(cad, pieces, modele, donnees, scene="reachy_pollen_fixations-options.xml"):
    """Positions d'assemblage au neutre, dans le repère du robot en mm."""
    import mujoco as mj
    import numpy as np

    xml = ET.parse(cad / scene)
    fichiers = {a.get("name"): (cad/a.get("file")).resolve()
                for a in xml.findall("asset/mesh[@file]")}
    # Le STL imprimé réunit le cou et la selle que MuJoCo représente séparément.
    if scene == "reachy_pollen_fixations-options.xml":
        fichiers["neck_reference_3dprint"] = cad/"pieces/platine/cou_avec_selle.stl"
    poses = {p: [] for p, _ in pieces}
    for body in xml.findall(".//worldbody//body"):
        for geom in body.findall("geom[@mesh]"):
            fichier = fichiers.get(geom.get("mesh"))
            if fichier not in poses:
                continue
            parent = donnees.body(modele.body(body.get("name")).id)
            base = parent.xmat.reshape(3, 3)
            rotation = np.empty(9)
            mj.mju_quat2Mat(rotation, np.fromstring(geom.get("quat","1 0 0 0"), sep=" "))
            origine = parent.xpos + base @ np.fromstring(geom.get("pos","0 0 0"), sep=" ")
            pose = {"rotation": (base @ rotation.reshape(3, 3)).tolist(),
                    "position": (1000*origine).tolist()}
            mesh = geom.get("mesh")
            if mesh in ("head_back_3dprint", "head_front_3dprint", "head_mic_3dprint"):
                pose["zone"] = "TETE"
            elif mesh in ("body_down_3dprint", "logement_body_down_3dprint", "jupe_K_125"):
                pose["zone"] = "CORPS_BAS"
            elif mesh == "body_top_3dprint":
                pose["zone"] = "CORPS"
            elif mesh == "antenna_body_3dprint":
                pose["zone"] = {"left_antenna": "MOYEU_G", "right_antenna": "MOYEU_D"}[body.find("joint").get("name")]
            poses[fichier].append(pose)
    return [{"nom": p.name, "mm": echelle, "poses": poses[p],
             "quantite": max(1,len(poses[p]))} for p,echelle in pieces]


def fichiers_communs(cad):
    """Indices stables, même si le montage change pendant le chargement des STL."""
    annexes = ("antenna_interface", "pastille_", "cassette_", "insert-jack-",
               "obturateur-", "cartouche-", "bride-cartouche-", "platine-amovible-")
    pieces = [(p, mm) for p, mm in inventaire(cad).items() if p.name.startswith(annexes)]
    pieces += [(p.resolve(), 1.) for p in (cad/"atelier-commun").glob("0[123]*/*.stl")]
    return sorted(pieces, key=lambda ligne: ligne[0].name)


def catalogue_commun(cad, pieces, apercu, neutre):
    import numpy as np

    dossier = cad / "atelier-commun"
    version = apercu.version
    lot = "02-AliExpress-K" if version == "AliExpress" else "03-Pollen-etude"
    donnees = montage(dossier, pieces, apercu.modele, neutre, version + ".xml")
    anciens = montage(cad, pieces, apercu.modele, neutre)
    tete = neutre.site("head")
    axes = tete.xmat.reshape(3,3)
    def pose(rep, centre):
        return dict(rotation=(axes @ rep).tolist(),
                    position=(tete.xpos*1000 + axes @ centre).tolist())

    # Les berceaux sont orientés pour le tranchage. Les remettre dans le repère
    # des dalles, avec le connecteur incliné de 30° vers le centre.
    retournement = np.diag([1., -1., -1.])
    face = np.eye(3)[[2,0,1]]
    optique = {"Pont-x2.stl": [], "Platine-camera.stl":
               [pose(face @ retournement, [34.4,0.,52.5])]}
    for sens, nom in ((-1,"Grand-oeil.stl"), (1,"Petit-oeil.stl")):
        angle = -sens*np.pi/6
        c, s = np.cos(angle), np.sin(angle)
        rotation = face @ np.array([[c,-s,0],[s,c,0],[0,0,1]])
        optique[nom] = [pose(rotation @ retournement, [39.,32.5*sens,52.5])]
        optique["Pont-x2.stl"].append(pose(rotation, [18.49,32.5*sens,52.5]))

    resultat = []
    for i, (fichier, _) in enumerate(pieces):
        if fichier.parent.name.startswith(("02-", "03-")) and fichier.parent.name != lot:
            continue
        piece = donnees[i] if fichier.parent.parent == dossier else anciens[i]
        if piece["nom"] in optique:
            piece["poses"] = optique[piece["nom"]]
            piece["quantite"] = len(piece["poses"])
        piece["indexSTL"] = i
        resultat.append(piece)
    return resultat
