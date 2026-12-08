"""Mesurer le trajet DHT22 sur le cycle enregistré du prototype S3."""
import json
import sys
import numpy as np
from encoche import BASE, CAO, TRAVAIL, cordon, cycle_reference, encoche, repere_et_cycle, solide_monde, trace_initiale
from controle import balayage
from verifier import mj, geometrie, solide


def controle(q):
    m, d, tr = repere_et_cycle()
    _, plaque, vis, _ = encoche(m, d, tr)
    cable = cordon(q, 1.2)
    ancien = trace_initiale()
    i = 0
    while i + 1 < min(len(q), len(ancien)) and np.allclose(q[i+1], ancien[i+1], atol=1e-5):
        i += 1
    j = -1
    while -j < min(len(q), len(ancien)) and np.allclose(q[j-1], ancien[j-1], atol=1e-5):
        j -= 1
    zone = cordon(q[i:len(q)+j+1], 1.2)
    boite = np.array(zone.bounding_box())
    bilan = {"fil_entier_pieces_fixes_mm": {}, "voisins_zone_modifiee": {}, "autres_fils_au_neutre_mm": {}}
    for nom in ["mg90s_stewart_3", "platine_henge_servo", "contreplaque_henge_servo"]:
        obs = plaque if nom == "contreplaque_henge_servo" else solide_monde(m,d,m.geom(nom).id)
        bilan["fil_entier_pieces_fixes_mm"][nom] = round(cable.min_gap(obs, 8), 4)
    source_routes = BASE/"passages-branches.json"
    if not source_routes.exists():
        source_routes = CAO/"passages-branches.json"
    for route in json.loads(source_routes.read_text("utf8")):
        if route["vers"] == "DHT22":
            continue
        deb, fin = route["sorties_prises_mm"]
        points = np.array([deb,*route["points_mm"],*route.get("raccord_ext_mm",[]),*route.get("raccord_usb_mm",[]),fin])
        rayon = route["rayon_enveloppe_mm"]
        ecarts = []
        for a,b in zip(points,points[1:]):
            if np.linalg.norm(a-b)<0.0001 or (np.maximum(a,b) < boite[:3]-rayon-4).any() or (np.minimum(a,b)>boite[3:]+rayon+4).any():
                continue
            ecarts.append(zone.min_gap(cordon([a,b],rayon), 3.5))
        if ecarts and min(ecarts)<3.5:
            bilan["autres_fils_au_neutre_mm"][route["de"]+" → "+route["vers"]]=round(min(ecarts),4)
    torse = d.body("body_down_3dprint")
    origine, rotation = 1000*torse.xpos.copy(), torse.xmat.reshape(3,3).copy()
    ids = [g for g in range(1,m.ngeom) if m.geom_group[g]!=3 and m.geom_type[g] in (mj.mjtGeom.mjGEOM_MESH,mj.mjtGeom.mjGEOM_CYLINDER,mj.mjtGeom.mjGEOM_BOX)]
    for phase, poses in np.load(cycle_reference()).items():
        rr, tt = [], []
        for pose in poses:
            d.qpos[:] = pose
            mj.mj_kinematics(m,d)
            inv = rotation @ torse.xmat.reshape(3,3).T
            rr.append(inv @ d.geom_xmat[ids].reshape(-1,3,3))
            tt.append(origine + 1000*(d.geom_xpos[ids]-torse.xpos) @ inv.T)
        rr, tt = np.array(rr), np.array(tt)
        tf = tr[phase]
        bilan["M2_"+phase] = balayage(vis, cable, tf[:,:,:3], tf[:,:,3], np.array(cable.bounding_box()), seuil=8)
        bilan["contreplaque_M2_"+phase] = balayage(vis, plaque, tf[:,:,:3], tf[:,:,3], np.array(plaque.bounding_box()), seuil=5)
        for k,g in enumerate(ids):
            r,t = rr[:,k],tt[:,k]
            rad = 1000*m.geom_rbound[g]+3.5
            if ((t.min(0)-rad>boite[3:])|(t.max(0)+rad<boite[:3])).any():
                continue
            nom = m.geom(g).name or m.body(m.geom_bodyid[g]).name+"/"+m.mesh(m.geom_dataid[g]).name
            if nom=="contreplaque_henge_servo":
                result = {"min_observe_mm": round(zone.min_gap(plaque, 4),4)}
            else:
                obj = solide(*geometrie(m,g))
                result = balayage(obj,zone,r,t,boite,seuil=3.5)
            if result and result["min_observe_mm"] is not None and result["min_observe_mm"] < 3.5:
                bilan["voisins_zone_modifiee"].setdefault(nom,{})[phase]=result["min_observe_mm"]
        print(phase,bilan["M2_"+phase], bilan["voisins_zone_modifiee"],flush=True)
    return bilan


if __name__=="__main__":
    from pathlib import Path
    p=Path(sys.argv[1])
    q = np.load(p) if p.suffix==".npy" else np.array(json.loads(p.read_text("utf8"))["points_avec_extremites_mm"])
    resultat=controle(q)
    (TRAVAIL/(p.stem+"-controle.json")).write_text(json.dumps(resultat,indent=2,ensure_ascii=False)+"\n","utf8")
    for phase in ("descente", "levee"):
        for paire in ("M2_", "contreplaque_M2_"):
            if resultat[paire+phase]["min_borne_mm"] < 3:
                raise SystemExit(f"Jeu inférieur à 3 mm : {paire}{phase}")
    if min(resultat["fil_entier_pieces_fixes_mm"].values()) <= 0:
        raise SystemExit("Contact du fil avec le MG90S S3 ou une platine")
    if any(valeur <= .03 for phases in resultat["voisins_zone_modifiee"].values() for valeur in phases.values()):
        raise SystemExit("Contact sur le tronçon modifié dans la tolérance de recherche")
    if any(valeur <= 0 for valeur in resultat["autres_fils_au_neutre_mm"].values()):
        raise SystemExit("Contact avec un cordon voisin au neutre")
