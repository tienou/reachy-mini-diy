"""Contrôles détaillés de S3 avec l'écrou logé et la cassette DHT22 déportée."""
import json
import numpy as np
from scipy.spatial.transform import Rotation
from adapter import BASE, SORTIE, ICI, VARIANTE_S3, pieces
from cao import M, tube, union
from controle import balayage
from verifier import mj, verifier
from poche_dht import DELTA, lire_stl

def qualification(variante="captif-coque"):
    sortie = SORTIE.with_name(SORTIE.name+"-"+variante)
    m = mj.MjModel.from_xml_path(str(sortie/"scene.xml"))
    d = mj.MjData(m)
    mj.mj_forward(m,d)
    pcs = pieces(variante)
    b = m.body("dc15_a01_horn_dummy_3").id
    coque = lire_stl(sortie/"body_top_3dprint.stl")
    if variante == VARIANTE_S3:
        from capteurs import vis_dht22
        tetes = vis_dht22()
        chemin = ICI.parents[2] / "impression-mm/passage-dht22/fil-dht22.json"
        fil_avant = json.loads(chemin.read_text("utf8"))
    else:
        capteur = lire_stl(sortie/"DHT22-options.stl")
        rot = Rotation.from_euler("z",150,degrees=True).as_matrix()
        bb = capteur.transform(np.c_[rot.T,np.zeros(3)]).bounding_box()
        origine = rot@np.array([bb[0]-.25,(bb[1]+bb[4])/2,105.0])
        tetes = union([tube(origine+rot@[-3.4,y,0],origine+rot@[-1.8,y,0],2.0) for y in (-12,12)])
    fils = {}
    routes = json.loads((BASE/"passages-branches.json").read_text("utf8"))
    for route in routes:
        if route["vers"] not in ("DHT22","S3"):
            continue
        points = np.array([route["sorties_prises_mm"][0], *route["points_mm"], route["sorties_prises_mm"][1]])
        points = points[np.r_[True,np.linalg.norm(np.diff(points,axis=0),axis=1)>.0001]]
        longueur = np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
        if route["vers"]=="DHT22":
            if variante == VARIANTE_S3:
                points = np.array(fil_avant["points_avec_extremites_mm"])
            else:
                points += np.clip(1-(longueur[-1]-longueur)/25,0,1)[:,None]*(rot@DELTA)
            trace = dict(de=route["de"],vers=route["vers"],points_avec_extremites_mm=np.round(points,5).tolist())
            (sortie/"fil-dht22.json").write_text(json.dumps(trace,indent=2)+"\n",encoding="utf-8")
        rayon = route["rayon_enveloppe_mm"]
        # Capsules : inclure les coudes et les extrémités, avec une enveloppe
        # légèrement majorée pour compenser la facettisation des boules.
        sphere = M.sphere(rayon*1.03,20)
        fils[route["vers"]] = union([M.batch_hull([sphere.translate(p),sphere.translate(q)]) for p,q in zip(points,points[1:])])
    torse = d.body("body_down_3dprint")
    origine_neutre = 1000*torse.xpos.copy()
    rotation_neutre = torse.xmat.reshape(3,3).copy()
    nut,vis,bras=pcs["ecrou_frein_m3"],pcs["vis_m3x18"],pcs["adaptateur"]
    bilan = dict(intersection_ecrou_bras_mm3=abs((nut^bras).volume()),
                 intersection_vis_bras_mm3=abs((vis^bras).volume()),
                 depassement_vis_mm=nut.bounding_box()[2]-vis.bounding_box()[2])
    trajectoires = np.load(BASE/"cycle.npz")
    if variante == VARIANTE_S3:
        cycle, bilan_cycle = [], {}
        verifier(cycle, True, str(sortie/"scene.xml"), bilan_cycle, [], pose_video=True)
        i, j = bilan_cycle["debut_descente"], bilan_cycle["debut_reveil"]
        phases = {"descente":np.array(cycle[i:j]), "levee":np.array(cycle[j:])}
        # Le balayage de toutes les pièces dans controle.py utilise ce même cycle.
        for phase, q in phases.items():
            np.testing.assert_allclose(q, trajectoires[phase], atol=1e-8, rtol=0)
        (ICI/f"cycle-{variante}.json").write_text(json.dumps(bilan_cycle,indent=2)+"\n",encoding="utf-8")
        trajectoires = phases
    for phase,poses in trajectoires.items():
        rr,tt=[],[]
        for q in poses:
            d.qpos[:]=q
            mj.mj_kinematics(m,d)
            inv = rotation_neutre@torse.xmat.reshape(3,3).T
            rr.append(inv@d.xmat[b].reshape(3,3))
            tt.append(origine_neutre+1000*inv@(d.xpos[b]-torse.xpos))
        mesures={}
        for nom,obs in {"coque":coque,"vis_couvercle_DHT":tetes,**fils}.items():
            candidats = [("adaptateur",bras),("ecrou",nut),("vis",vis)]
            if variante == VARIANTE_S3:
                candidats += [(n,pcs[n]) for n in ("palonnier_fourni", "fixations_m2")]
            for n,p in candidats:
                mesures[n+"/"+nom] = balayage(p,obs,np.array(rr),np.array(tt),np.array(obs.bounding_box()),seuil=8)
        bilan[phase]=mesures
    (ICI/f"detail-{variante}.json").write_text(json.dumps(bilan,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variante", choices=("captif-coque", VARIANTE_S3), default="captif-coque")
    qualification(parser.parse_args().variante)
