"""Contrôle du volume balayé par les deux cordons pour les sorties de 4,5 à 6 mm."""
import json
import sys
from pathlib import Path

import manifold3d as md
import numpy as np

DOSSIER = Path(__file__).resolve().parent
sys.path.insert(0, str(DOSSIER.parent))
from essai_bague import ROOT, Etude, bvh, ecart, geometrie, mj, surface
from routage_connecteurs import POSES


def troncons(nom):
    with np.load(DOSSIER / (nom + ".npz")) as fichier:
        coins = fichier["verts"]
        delta = fichier["delta"][:, None, :]
    # Chaque section se déplace linéairement avec la cote de sortie. L'enveloppe
    # convexe contient aussi toutes les positions intermédiaires des deux sections.
    return [np.concatenate([(coins + h * delta)[i:i+2].reshape(8, 3) for h in (-.75, .75)])
            for i in range(len(coins) - 1)]


def enveloppe(nom):
    return md.Manifold.batch_boolean([md.Manifold.hull_points(p) for p in troncons(nom)], md.OpType.Add)


def verifier():
    etude = Etude(ROOT / "pollen-diy/scene-compact-k.xml")
    etude.torse = etude.d.body("xl_330")
    etude.r0 = etude.torse.xmat.reshape(3, 3).copy()
    etude.t0 = etude.torse.xpos.copy() * 1000
    etude.ids, etude.mobiles, etude.objets = [], [], []
    fixes = {}
    for i in range(1, etude.m.ngeom):
        if etude.m.geom_group[i] == 3 or etude.m.geom_type[i] not in (
            mj.mjtGeom.mjGEOM_MESH, mj.mjtGeom.mjGEOM_BOX, mj.mjtGeom.mjGEOM_CYLINDER):
            continue
        nom = etude.m.geom(i).name or etude.m.mesh(etude.m.geom_dataid[i]).name
        if nom.startswith(("suite_", "terminaison_")):
            continue
        v, f = geometrie(etude.m, i)
        if etude.m.geom_bodyid[i] == etude.torse.id:
            fixes[nom] = bvh(v @ etude.d.geom_xmat[i].reshape(3, 3).T + 1000*etude.d.geom_xpos[i], f)
        else:
            etude.ids.append(i)
            etude.mobiles.append(nom)
            etude.objets.append((bvh(v, f), np.linalg.norm(v, axis=1).max(), v.min(0), v.max(0)))
    plans = {n: surface(enveloppe(n)) for n in ("JR15", "JR17")}
    objets = {n: bvh(*g) for n, g in plans.items()}
    bilan = {"jeu_entre_cordons_mm": ecart(*objets.values()), "fixes_mm": {}, "phases": {}}
    for nom, obj in objets.items():
        bilan["fixes_mm"][nom] = {k: round(ecart(obj, fixes[k]), 4)
            for k in ("nappe_flex", "flex_xiao", "flex_circular4", "head_back_3dprint", "head_front_3dprint")}
    # JR17 contourne la XIAO par son bord. Contrôler les distances non arrondies.
    for obstacle, seuil in (("flex_xiao", 3.0), ("nappe_flex", 3.22975)):
        jeu = ecart(objets["JR17"], fixes[obstacle])
        if jeu < seuil:
            raise ValueError(f"JR17 trop près de {obstacle} : {jeu:.5f} mm (minimum {seuil} mm)")
    bilan["support_nappe_mm"] = {}
    for nom, lettre in (("JR15", "l"), ("JR17", "r")):
        support = fixes["antenna_holder_" + lettre + "_3dprint"]
        bilan["support_nappe_mm"][nom] = round(ecart(support, fixes["nappe_flex"]), 4)
        if min(bilan["support_nappe_mm"][nom], bilan["fixes_mm"][nom]["nappe_flex"]) < 3.:
            raise ValueError(f"{nom} : la scène chargée ne dégage pas la nappe")
    with np.load(POSES) as seq:
        for phase, poses in seq.items():
            trace = etude.trace(poses)
            jeux = {n: etude.minimum(trace, g) for n, g in plans.items()}
            bilan["phases"][phase] = {"poses":len(poses), "jeux_mobiles_mm_bornes_a_8":jeux}
            if any(val[0] < 3. for val in jeux.values()):
                raise ValueError(f"{phase} : passage trop près du mécanisme {jeux}")
            print(phase, len(poses), jeux, flush=True)
    (DOSSIER / "controle-mouvements.json").write_text(json.dumps(bilan, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    verifier()
