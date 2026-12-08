"""Vérifier les six adaptateurs dans les poses mesurées de leur propre simulation."""
import argparse
import json
from pathlib import Path

import numpy as np

from controle import balayage
from six_biellettes import pieces_archivees
from cao import union
from verifier import geometrie, mj, solide


def verifier_phase(dossier, phase, branches=range(1, 7)):
    modele = mj.MjModel.from_xml_path(str(dossier/"scene.xml"))
    d = mj.MjData(modele)
    obstacles = [i for i in range(1, modele.ngeom) if modele.geom_group[i] != 3]
    corps = [modele.body("dc15_a01_horn_dummy"+("" if i == 1 else f"_{i}")).id
             for i in range(1, 7)]
    with np.load(dossier/"poses.npz") as archive:
        poses = archive[phase]
    rotations, positions, rbras, tbras = [], [], [], []
    for q in poses:
        d.qpos[:] = q
        mj.mj_kinematics(modele, d)
        rotations.append(d.geom_xmat[obstacles].reshape(-1, 3, 3).copy())
        positions.append(d.geom_xpos[obstacles]*1000)
        rbras.append(d.xmat[corps].reshape(-1, 3, 3).copy())
        tbras.append(d.xpos[corps]*1000)
    rotations, positions = np.array(rotations), np.array(positions)
    rbras, tbras = np.array(rbras), np.array(tbras)
    geometries, mesures = {}, {}
    for j, b in enumerate(corps):
        if j+1 not in branches:
            continue
        pieces = pieces_archivees(dossier, modele, b, j+1)
        bras = union(pieces.values())
        sans_douille = union([p for n, p in pieces.items() if n != "palonnier_fourni"])
        for index, g in enumerate(obstacles):
            proprietaire = modele.geom_bodyid[g]
            if proprietaire == b:
                continue
            nom = modele.geom(g).name
            if not nom:
                nom = modele.body(proprietaire).name+"/"+modele.mesh(modele.geom_dataid[g]).name
            # À la sortie de l'axe seule la douille cannelée s'engage dans le moteur.
            propre_servo = nom == f"mg90s_stewart_{j+1}"
            mobile = sans_douille if propre_servo else bras
            seuil = 6.5 if nom == "fil_option_dht22" else 1.1
            if nom in ("contreplaque_henge_servo", "platine_henge_servo"):
                seuil = 2.
            inv = rotations[:, index].transpose(0, 2, 1)
            r = inv @ rbras[:, j]
            t = (inv @ (tbras[:, j]-positions[:, index])[:, :, None])[:, :, 0]
            bb = np.array(mobile.bounding_box())
            centre = (bb[:3]+bb[3:])/2
            rayon = np.linalg.norm(bb[:3]-centre)
            if np.linalg.norm(r@centre+t, axis=1).min() > rayon+1000*modele.geom_rbound[g]+seuil:
                continue
            if g not in geometries:
                v, f = geometrie(modele, g)
                geometries[g] = solide(v, f), np.r_[v.min(0), v.max(0)]
            forme, limites = geometries[g]
            resultat = balayage(mobile, forme, r, t, limites, seuil)
            if resultat and resultat["pose"] is not None:
                mesures[f"S{j+1} | {nom}"] = resultat
        print(phase, f"S{j+1}", [(k, v["min_borne_mm"]) for k, v in mesures.items()
              if k.startswith(f"S{j+1} | ") and (v["min_borne_mm"] < 1 or "dht22" in k)], flush=True)
    # La biellette articulée et l'adaptateur tournent dans deux repères distincts.
    fil = modele.geom("fil_option_dht22").id
    indice_fil = obstacles.index(fil)
    inverse = rotations[:, indice_fil].transpose(0, 2, 1)
    v, f = geometrie(modele, fil)
    gaine = solide(v, f)
    for numero in branches:
        suffixe_rod = "" if numero == 1 else f"_{numero}"
        rod = modele.body("stewart_link_rod"+suffixe_rod)
        g = next(i for i in obstacles if modele.geom_bodyid[i] == rod.id
                 and modele.mesh(modele.geom_dataid[i]).name == "stewart_link_rod")
        k = obstacles.index(g)
        r = inverse @ rotations[:, k]
        t = (inverse @ (positions[:, k]-positions[:, indice_fil])[:, :, None])[:, :, 0]
        mesure = balayage(solide(*geometrie(modele, g)), gaine, r, t, np.r_[v.min(0), v.max(0)], 8.)
        if mesure and mesure["pose"] is not None:
            mesures[f"Biellette {numero} | fil_option_dht22"] = mesure
    suffixe = "-".join(map(str, branches))
    (dossier/f"jeux-{phase}-{suffixe}.json").write_text(json.dumps(mesures, indent=2)+"\n", "utf8")
    return mesures


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dossier", type=Path)
    cli.add_argument("phase", choices=("descente", "repos", "reveil"))
    cli.add_argument("--branches", nargs="+", type=int, choices=range(1, 7), default=range(1, 7))
    args = cli.parse_args()
    verifier_phase(args.dossier.resolve(), args.phase, args.branches)
