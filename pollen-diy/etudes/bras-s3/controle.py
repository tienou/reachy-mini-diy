"""Balayage des surfaces, avec borne de déplacement sur les poses intermédiaires."""
import itertools
import json
import numpy as np
from adapter import BASE, ICI, VARIANTE_S3, construire, pieces
from verifier import mj, geometrie, solide
from cao import exporter

SEUIL = 3.0
TOL = 0.03


def coins(limites):
    return np.array(list(itertools.product(*zip(limites[:3], limites[3:]))))


def balayage(piece, obstacle, r, t, boite_obs, seuil=SEUIL):
    # Transformations de la pièce dans le repère local de l'obstacle.
    sommets = coins(piece.bounding_box())
    coins_poses = sommets @ r.transpose(0, 2, 1) + t[:, None, :]
    ecarts = np.maximum(boite_obs[:3]-coins_poses.max(1), coins_poses.min(1)-boite_obs[3:])
    bas = np.linalg.norm(np.maximum(ecarts, 0), axis=1)
    if bas.min() >= seuil:
        return None
    meilleur, indice, volume = seuil, None, 0.0
    def intervalle(a, b):
        nonlocal meilleur, indice, volume
        if bas[a:b+1].min() >= meilleur or meilleur == 0:
            return
        i = (a+b)//2
        mobile = piece.transform(np.c_[r[i], t[i]])
        valeur = float(mobile.min_gap(obstacle, seuil + 1))
        if valeur < meilleur:
            meilleur, indice = valeur, i
            if valeur == 0:
                volume = abs((mobile ^ obstacle).volume())
        # Distance de surfaces 1-Lipschitz pour le déplacement de toute la pièce.
        deplacement = np.linalg.norm(coins_poses[a:b+1]-coins_poses[i], axis=2).max()
        if valeur - deplacement >= meilleur-TOL or meilleur == 0:
            return
        if a < i:
            intervalle(a, i-1)
        if i < b:
            intervalle(i+1, b)
    intervalle(0, len(t)-1)
    if indice is None and bas.min() >= seuil:
        return None
    return dict(min_borne_mm=round(max(0, meilleur-TOL), 3),
                min_observe_mm=round(meilleur, 4) if indice is not None else None,
                pose=indice, intersection_observee_mm3=round(volume, 5))


def executer(variante="origine"):
    sortie = construire(variante)
    m = mj.MjModel.from_xml_path(str(sortie/"scene.xml"))
    d = mj.MjData(m)
    bras = m.body("dc15_a01_horn_dummy_3").id
    candidats = pieces(variante)
    # Joint cannelé / axe du servo et bille S3 / vis ont des contacts voulus.
    obstacles = [i for i in range(1, m.ngeom) if m.geom_group[i]!=3 and m.geom_bodyid[i]!=bras]
    def etiquette(g):
        return m.geom(g).name or m.body(m.geom_bodyid[g]).name+"/"+m.mesh(m.geom_dataid[g]).name
    bilan = {}
    geoms = {i:geometrie(m, i) for i in obstacles}
    formes = {}
    for phase, poses in np.load(BASE/"cycle.npz").items():
        rotations, positions, rbras, tbras = [], [], [], []
        for q in poses:
            d.qpos[:] = q
            mj.mj_kinematics(m, d)
            rotations.append(d.geom_xmat[obstacles].reshape(-1,3,3).copy())
            positions.append(1000*d.geom_xpos[obstacles])
            rbras.append(d.xmat[bras].reshape(3,3).copy())
            tbras.append(1000*d.xpos[bras])
        rotations, positions = np.array(rotations), np.array(positions)
        mesures = {}
        for j,g in enumerate(obstacles):
            branche4 = m.geom_bodyid[g] == m.body("dc15_a01_horn_dummy_4").id
            seuil = 8.0 if variante == VARIANTE_S3 and branche4 else SEUIL
            v, f = geoms[g]
            bbox = np.r_[v.min(0), v.max(0)]
            inv = rotations[:,j].transpose(0,2,1)
            r, t = inv @ rbras, (inv @ (tbras-positions[:,j])[:,:,None])[:,:,0]
            for nom, piece in candidats.items():
                if nom=="palonnier_fourni" and etiquette(g)=="mg90s_stewart_3":
                    continue
                sommets = coins(piece.bounding_box())
                centre = sommets.mean(0)
                c = (r @ centre) + t
                rayon = np.linalg.norm(sommets[0]-centre)
                if np.linalg.norm(np.maximum(np.maximum(bbox[:3]-c, c-bbox[3:]), 0),axis=1).min() > rayon+seuil:
                    continue
                if g not in formes:
                    formes[g]=solide(v,f)
                res=balayage(piece, formes[g], r, t, bbox, seuil)
                if res:
                    mesures[nom+" | "+etiquette(g)] = res
        bilan[phase] = dict(poses=len(poses), paires_proches=mesures)
        print(phase, [(k,v["min_observe_mm"]) for k,v in mesures.items() if v["pose"] is not None],flush=True)
    rapport = "mesures.json" if variante=="origine" else f"mesures-{variante}.json"
    (ICI/rapport).write_text(json.dumps(bilan, ensure_ascii=False,indent=2)+"\n", encoding="utf-8")
    if variante == VARIANTE_S3:
        livrer_adaptateur(candidats["adaptateur"], bilan)


def livrer_adaptateur(bras, bilan):
    """Remplacer le STL d'essai seulement après contrôle des deux mouvements."""
    for phase in ("descente", "levee"):
        mesures = bilan[phase]["paires_proches"]
        for piece in ("adaptateur", "palonnier_fourni", "fixations_m2"):
            paire = piece+" | dc15_a01_horn_dummy_4/mp01062_stewart_arm_3"
            if mesures[paire]["min_borne_mm"] < 3:
                raise ValueError(f"{phase} : jeu insuffisant pour {paire}")
        if any(m["min_borne_mm"] <= 0 for m in mesures.values()):
            raise ValueError(f"{phase} : une pièce ne dispose pas d'un jeu positif confirmé")
    fichier = ICI/"adaptateur-S3-40mm-ecrou-loge.stl"
    temporaire = fichier.with_suffix(".tmp.stl")
    exporter(temporaire, bras.translate([0, 0, -bras.bounding_box()[2]]))
    temporaire.replace(fichier)


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variante", choices=("origine", "inversee", "inversee-fraisee", "captif", "captif-coque", VARIANTE_S3), default="origine")
    executer(parser.parse_args().variante)
