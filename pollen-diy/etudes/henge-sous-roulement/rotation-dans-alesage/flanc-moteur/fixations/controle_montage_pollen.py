"""Contrôler le bras commun déporté et ses cales de 1,5 et 2,5 mm sur l'empilage actuel.

L'option --mesurer ajoute le contrôle des distances (python-fcl 0.7).
Les contacts fonctionnels entre la bille intérieure, la vis et le palonnier
sont exclus. L'œil extérieur et les cinq branches voisines restent contrôlés.
"""
import argparse

from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np

from base_etude import sauver
from champ import CACHE
from controle import balayage
from controle_variantes import construire_scene
from essai_repli import CONSIGNES
from mouvements import gestes
from verifier import mj, verifier, geometrie, solide


def scene_six_entretoises():
    scene, branches = construire_scene("pollen", 0)
    modele = ET.parse(scene)
    robot = ET.parse(CACHE / modele.find("include").get("file"))
    from cao import cyl, exporter
    from languettes import outil_corps, jupe_imprimable
    from poche_dht import lire_stl

    ancien = robot.find("./asset/mesh[@name='S1_adaptateur']")
    bras_origine = lire_stl(Path(ancien.get("file")))
    # Une rampe de 11 mm décale la portée M3 sans amincir aucune coupe en X.
    recul = 1.25
    distal, moyeu = bras_origine.split_by_plane((1, 0, 0), 16.)
    bout, rampe = distal.split_by_plane((1, 0, 0), 27.)
    rampe = rampe.transform([[1,0,0,0], [0,1,0,0], [-recul/11.,0,1,16.*recul/11.]])
    leveur = moyeu + rampe + bout.translate((0,0,-recul))
    assert len(leveur.decompose()) == 1 and abs(leveur.volume()-bras_origine.volume()) < .01
    fichier = CACHE / "bras-commun-pollen-40mm.stl"
    exporter(fichier, leveur)
    ET.SubElement(robot.find("asset"), "mesh", name="bras_etage", file=fichier.name, scale=".001 .001 .001")

    # Raccourcir les deux languettes libres de la jupe. Les faces de la
    # cloison gardent leur épaisseur. Coordonnées locales du corps en mm.
    outil = outil_corps()
    mur = robot.find("./asset/mesh[@name='paroi_poche']")
    paroi = lire_stl(CACHE/mur.get("file"))
    chute = paroi ^ outil
    for groupe in ("HP","Pi","Servo"):
        support = lire_stl(CACHE/f"{groupe}-support-corps.stl")
        distance_support = chute.min_gap(support,20.)
        print("Distance du retrait au support",groupe,distance_support,flush=True)
        assert distance_support > 3.
    retouche = paroi - outil
    assert len(retouche.decompose()) == 1
    exporter(CACHE/"paroi-languette-pollen.stl", retouche)
    mur.set("file","paroi-languette-pollen.stl")

    jupe = lire_stl(CACHE/"jupe.stl")
    finie = jupe_imprimable(jupe)
    assert abs((jupe.volume()-finie.volume())-chute.volume()) < .05
    exporter(CACHE/"jupe-commune-languette.stl", finie)
    vis_origine = lire_stl(CACHE/robot.find("./asset/mesh[@name='vis_bague']").get("file"))
    for n in range(1,7):
        suffixe = "" if n==1 else f"_{n}"
        bras = robot.find(f".//body[@name='dc15_a01_horn_dummy{suffixe}']")
        bras.find(f"geom[@name='S{n}_adaptateur']").set("mesh","bras_etage")
        cale = 1.5 if n in (1,6) else 2.5
        cible = (5.1 + cale - recul) / 1000
        delta = cible - float(bras.find("body").get("pos").split()[2])
        for noeud in (bras.find("body"),bras.find("geom[@mesh='stewart_link_ball']")):
            xyz = np.fromstring(noeud.get("pos"),sep=" ")
            xyz[2] += delta
            noeud.set("pos"," ".join(map(str,xyz)))
        vis = bras.find(f"geom[@name='S{n}_vis_m3x14_5']")
        # La vis M3 x 18 est recoupée côté filetage, la tête fraisée reste intacte.

        hauteur_tete = vis_origine.bounding_box()[5] + cale - 2.5 - recul
        longueur = 16. if n in (1,6) else 17.
        cle = f"vis_retaillee_{n}"
        deplacee = vis_origine.translate((0,0,cale-2.5-recul))
        vis_finale, _ = deplacee.split_by_plane((0,0,1),hauteur_tete-longueur)
        path_vis = CACHE/(cle+".stl")
        exporter(path_vis,vis_finale)
        ET.SubElement(robot.find("asset"),"mesh",name=cle,file=path_vis.name,scale=".001 .001 .001")
        vis.set("mesh",cle)
        bague = bras.find(f"geom[@name='S{n}_bague']")
        if bague is None:
            bague = ET.SubElement(bras,"geom",name=f"S{n}_bague",attrib={"class":"visual","density":"7850"})
        nom_bague = f"cale_{n}"
        cale_solide = cyl(40,0,2.5,.1-recul,.1-recul+cale)-cyl(40,0,1.6,-2.,4.)
        path_cale = CACHE/(nom_bague+".stl")
        exporter(path_cale,cale_solide)
        ET.SubElement(robot.find("asset"),"mesh",name=nom_bague,file=path_cale.name,scale=".001 .001 .001")
        bague.set("mesh",nom_bague)
        ecrou = bras.find(f"geom[@name='S{n}_ecrou_m3']")
        ecrou.set("pos",f"0 0 {-recul/1000}")
    xml = CACHE / "robot-pollen-montage-final.xml"
    robot.write(xml, encoding="utf-8")
    modele.find("include").set("file", xml.name)
    sortie = CACHE / "scene-pollen-montage-final.xml"
    modele.write(sortie, encoding="utf-8")

    from profil_s1 import rotations
    from six_biellettes import inertie
    m = mj.MjModel.from_xml_path(str(sortie))
    for n in range(1, 7):
        b = m.geom_bodyid[m.geom(f"S{n}_adaptateur").id]
        composants = []
        for g in np.flatnonzero(m.geom_bodyid == b):
            nom = m.geom(g).name
            densite = 1240 if nom.endswith("_adaptateur") else 1140 if nom.endswith("_fourni") else 7850
            v, f = geometrie(m, g)
            composants.append((v @ rotations(m.geom_quat[g]).T + 1000*m.geom_pos[g], f, densite))
        element = robot.find(f".//body[@name='{m.body(b).name}']/inertial")
        element.attrib.clear()
        element.attrib.update(inertie(composants))
    robot.write(xml, encoding="utf-8")
    return sortie, branches


class Maillage:
    """Réutiliser le BVH des triangles, et confirmer les contacts avec les solides."""
    def __init__(self, modele, geom):
        import fcl
        self.fcl = fcl
        v, f = geometrie(modele, geom)
        self.solide = solide(v, f)
        bvh = fcl.BVHModel()
        bvh.beginModel(len(f), len(v))
        bvh.addSubModel(np.asarray(v, dtype=float), np.asarray(f, dtype=np.int32))
        bvh.endModel()
        self.objet = fcl.CollisionObject(bvh)
        self.pose = np.eye(4)[:3].copy()

    def bounding_box(self):
        return self.solide.bounding_box()

    def transform(self, pose):
        self.pose = pose
        return self

    def min_gap(self, autre, plafond):
        fcl = self.fcl
        self.objet.setTransform(fcl.Transform(self.pose[:, :3], self.pose[:, 3]))
        autre.objet.setTransform(fcl.Transform())
        distance = fcl.distance(self.objet, autre.objet, fcl.DistanceRequest(), fcl.DistanceResult())
        return max(0., min(distance, plafond))

    def __xor__(self, autre):
        return self.solide.transform(self.pose) ^ autre.solide


def paires_controle(branches):
    bras = [f"S{i}_adaptateur" for i in range(1, 7)]
    vis = [f"S{i}_vis_m3x14_5" for i in range(1, 7)]
    bagues = [f"S{i}_bague" for i in range(1, 7)]
    ecrous = [f"S{i}_ecrou_m3" for i in range(1, 7)]
    fixes = ["pi-axial", "servo2040_cablee", "makermind", "henge", "henge_connectique",
             "couvercle_etage", "plateau_rotation_modifie", "bearing_6012zz",
             "fil_option_dht22", "DHT22", "LD2450", "Pi-support", "Servo-support",
             "HP-support", "Pi-vis", "Servo-vis", "HP-vis", "HP-clips"]
    moteurs = [f"mg90s_stewart_{i}" for i in range(1, 7)]
    groupes = list(zip(branches, bras, vis, bagues, ecrous))
    for i, groupe in enumerate(groupes):
        tige, levier, v, bague, ecrou = groupe
        yield "bras-oeil", tige, levier
        for piece in (v, bague, ecrou):
            yield "fixation-oeil", tige, piece
        for voisin in groupes[i+1:]:
            for a in groupe:
                for b in voisin:
                    yield "branches-voisines", a, b
        for a in groupe:
            for b in fixes + moteurs:
                yield "empilage", a, b


def tester(dossier, reference=False, *, scene_preparee=None):
    dossier.mkdir(parents=True, exist_ok=True)
    if scene_preparee is None:
        scene_preparee = construire_scene("pollen", 0) if reference else scene_six_entretoises()
    scene, tiges = scene_preparee
    trajet, repos, cycle = [], [], {}
    m, eveil, _ = verifier(trajet, True, str(scene), cycle, repos, pose_video=True)
    d, r = cycle["debut_descente"], cycle["debut_reveil"]
    phases = {"descente": trajet[d:r-len(repos)+1], "repos": repos, "reveil": trajet[r:]}
    mouvements, amplitudes = gestes(m, eveil, CONSIGNES)
    phases.update(mouvements)
    from emotions_six import poses_atelier
    np.savez(dossier/"origine.npz", levee=phases["reveil"][-1])
    for direction, trace in mouvements.items():
        np.savez(dossier/(direction+".npz"), poses=trace)
    poses_atelier(m, dossier)
    phases["expressions_atelier"] = np.load(dossier/"poses-ateliers.npy")
    np.savez_compressed(dossier/"poses.npz", **phases)
    sauver(dossier/"cycle.json", dict(cycle=cycle, gestes=amplitudes))
    assert cycle["zones_min"] == 4 and cycle["avertissements"] == 0
    assert cycle["repos_sans_couple"]["releves_avec_quatre_zones"] == 120
    assert cycle["retour_mm"] < 1 and cycle["reveil_corrige"]["orientation_deg"] < 1
    return scene, tiges


def mesurer(scene, tiges, dossier, *, paires=None):
    m = mj.MjModel.from_xml_path(str(scene))
    etat = mj.MjData(m)
    exiger_geometries = paires is not None or "montage-final" in scene.name
    attendues = list(paires_controle(tiges)) if paires is None else list(paires)
    paires = [(g,a,b) for g,a,b in attendues
              if all(mj.mj_name2id(m, mj.mjtObj.mjOBJ_GEOM, s) >= 0 for s in (a,b))]
    if exiger_geometries and len(paires) != len(attendues):
        raise ValueError("Géométrie manquante dans le contrôle des six branches")
    noms = sorted({n for _,a,b in paires for n in (a,b)})
    ids = [m.geom(n).id for n in noms]
    maillages = {n:Maillage(m,i) for n,i in zip(noms,ids)}
    controle = {}
    for phase, poses in np.load(dossier/"poses.npz").items():
        R, T = [], []
        for q in poses:
            etat.qpos[:] = q
            mj.mj_kinematics(m, etat)
            R.append(etat.geom_xmat[ids].reshape(-1,3,3).copy())
            T.append(1000*etat.geom_xpos[ids])
        R, T = np.array(R), np.array(T)
        proches = []
        for famille, a, b in paires:
            i,j = noms.index(a),noms.index(b)
            inv = R[:,j].transpose(0,2,1)
            rot = inv @ R[:,i]
            pos = (inv @ (T[:,i] - T[:,j])[:,:,None])[:,:,0]
            limite = 4.1 if famille == "bras-oeil" else 3.08
            mesure = balayage(maillages[a],maillages[b],rot,pos,np.array(maillages[b].bounding_box()),limite)
            if mesure and mesure["min_observe_mm"] is not None:
                proches.append(dict(famille=famille, a=a, b=b, **mesure))
        controle[phase] = {"poses":len(poses),"passages":proches}
        print(phase, {g:min((p["min_borne_mm"],p["a"],p["b"]) for p in proches if p["famille"]==g)
                         for g in sorted({p["famille"] for p in proches})},flush=True)
        sauver(dossier/"distances.json",controle)


def valider(controle):
    """Séparer le seuil bras–œil des jeux propres à l’articulation et aux carters."""
    phases = {"descente", "repos", "reveil", *CONSIGNES, "expressions_atelier"}
    if set(controle) != phases:
        raise ValueError("Trajectoires manquantes")
    for phase, mesures in controle.items():
        for p in mesures["passages"]:
            a, b = p["a"], p["b"]
            # Les billes sont traversées par du M3. Surveiller tout contact de
            # l’œil mobile, y compris avec sa propre vis et sa cale.
            seuil = 3.
            if p["famille"] == "fixation-oeil":
                seuil = .60
            elif a.startswith("bielle_") and b.startswith("bielle_"):
                seuil = 1.95
            elif a.endswith("_adaptateur") and b == "mg90s_stewart_"+a[1]:
                seuil = 1.80
            if p["min_borne_mm"] < seuil or p["intersection_observee_mm3"] != 0:
                raise ValueError(f"{phase}, {a} / {b} : {p['min_borne_mm']} mm (seuil {seuil})")

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sortie", type=Path)
    cli.add_argument("--reference", action="store_true")
    cli.add_argument("--mesurer", action="store_true")
    args = cli.parse_args()
    sc, tiges = tester(args.sortie, args.reference)
    if args.mesurer:
        mesurer(sc,tiges,args.sortie)
        if not args.reference:
            import json
            valider(json.loads((args.sortie/"distances.json").read_bytes()))
