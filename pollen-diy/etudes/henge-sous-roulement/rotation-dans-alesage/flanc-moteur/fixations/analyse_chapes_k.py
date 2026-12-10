"""Comparer les bras de référence et d'essai avec les 12 enveloppes K sur l'empilage actuel."""
import argparse
import json
import xml.etree.ElementTree as ET
from itertools import combinations

import numpy as np

from base_etude import ROOT, sauver
from champ import CACHE
from controle_montage_pollen import mesurer, tester
from controle_variantes import construire_scene
from verifier import mj, geometrie, solide

def sensibilite(modele, dossier):
    """Conserver les poses témoins à Ø10 pour mesurer l'effet du diamètre seul."""
    rapport = json.loads((dossier/"distances.json").read_bytes())
    etat = mj.MjData(modele)
    resultat = {}
    with np.load(dossier/"poses.npz") as traces:
        for phase,famille in (("descente","bras-oeil"),("reveil","branches")):
            candidats = (p for p in rapport[phase]["passages"] if p["famille"]==famille)
            temoin = min(candidats,key=lambda p:p["min_observe_mm"])
            noms = (temoin["a"], temoin["b"])
            etat.qpos[:] = traces[phase][temoin["pose"]]
            mj.mj_kinematics(modele,etat)
            distances = {}
            for diametre in (10,9,8):
                formes = []
                for nom in noms:
                    g = modele.geom(nom).id
                    if nom.endswith(("_bas","_haut")):
                        modele.geom_size[g,0] = diametre/2000
                    v,f = geometrie(modele,g)
                    formes.append(solide(v@etat.geom_xmat[g].reshape(3,3).T+1000*etat.geom_xpos[g],f))
                distances[diametre] = formes[0].min_gap(formes[1],5.)
            resultat[phase] = dict(pieces=noms,pose=temoin["pose"],jeux=distances)
    sauver(dossier/"sensibilite-temoins.json",resultat)

def analyser(recul):
    scene, segments = construire_scene("aliexpress", 2 if recul==2 else 0)
    modele = ET.parse(scene)
    robot = ET.parse(CACHE/modele.find("include").get("file"))
    ref = CACHE/"scene-pollen-montage-final.xml"
    if not ref.is_file():
        from controle_montage_pollen import scene_six_entretoises
        scene_six_entretoises()
    reference = ET.parse(CACHE/ET.parse(ref).find("include").get("file"))
    # Même jupe et supports que sur la dernière version de l'empilage.
    mur = "./asset/mesh[@name='paroi_poche']"
    robot.find(mur).set("file", reference.find(mur).get("file"))
    if recul==1.25:
        # Le bras courant a également ses propres centres de bille. Garder les
        # six repères de cette scène et remplacer seulement les corps de bielle.
        for i in range(1,7):
            nom="stewart_link_rod"+(f"_{i}" if i>1 else "")
            chemin=f".//body[@name='{nom}']"
            origine=robot.find(chemin)
            cible=reference.find(chemin)
            cible.remove(cible.find("geom[@mesh='stewart_link_rod']"))
            for segment in segments:
                el=origine.find(f"geom[@name='{segment}']")
                if el is not None: cible.append(el)
        robot=reference
        modele=ET.parse(ref)
    elif recul==2:
        stl = ROOT/"impression-mm/biellettes-aliexpress/essai-2mm/bras-MG90S-40mm-essai-unitaire.stl"
        for i in range(1,7):
            robot.find(f"./asset/mesh[@name='S{i}_adaptateur']").set("file",str(stl))
    tag = f"analyse-chapes-K-recul-{recul:g}"
    robot.write(CACHE/(tag+"-robot.xml"),encoding="utf-8")
    modele.find("include").set("file",tag+"-robot.xml")
    scene = CACHE/(tag+".xml")
    modele.write(scene,encoding="utf-8")
    dossier = ROOT/"build/analyse-chapes-K"/tag
    tester(dossier,scene_preparee=(scene,segments))
    m=mj.MjModel.from_xml_path(str(scene))
    bras=[f"S{i}_adaptateur" for i in range(1,7)]
    fixes=["couvercle_etage","fil_option_dht22","makermind","servo2040_cablee","pi-axial","henge",
           "henge_connectique","HP-support","Pi-support","Servo-support","plateau_rotation_modifie",
           "bearing_6012zz","DHT22","LD2450",*[f"mg90s_stewart_{i}" for i in range(1,7)]]
    paires=[("bras-oeil",s,b) for s in segments for b in bras]
    paires += [("empilage",s,b) for s in segments+bras for b in fixes]
    paires += [("branches",a,b) for a,b in combinations(segments,2) if a.split("_")[1]!=b.split("_")[1]]
    assert len(segments)==18 and all(m.geom(k).id>=0 for k in fixes)
    mesurer(scene,segments,dossier,paires=paires)
    if recul==2: sensibilite(m,dossier)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("recul",type=float,choices=(0,1.25,2))
    analyser(cli.parse_args().recul)
