"""Contrôle du sens de la vis et du jeu autour de l'écrou, quelle que soit son orientation."""
import json
import math
import numpy as np
from adapter import BASE, ICI, RAYON, SORTIE, pieces, cyl
from controle import balayage
from verifier import mj, geometrie, solide

def controler():
    m = mj.MjModel.from_xml_path(str(SORTIE.with_name(SORTIE.name+"-inversee")/"scene.xml"))
    d = mj.MjData(m)
    corps = m.body("dc15_a01_horn_dummy_3").id
    g = next(i for i in range(m.ngeom) if m.geom_bodyid[i]==m.body("stewart_link_rod_3").id)
    v, f = geometrie(m,g)
    oeil = solide(v,f)
    coque_id = next(i for i in range(m.ngeom) if m.geom_dataid[i]>=0 and
                    m.mesh(m.geom_dataid[i]).name=="body_top_3dprint")
    coque = solide(*geometrie(m,coque_id))
    bbox = np.r_[v.min(0),v.max(0)]
    bille_id = next(i for i in range(m.ngeom) if m.geom_bodyid[i]==corps and m.mesh(m.geom_dataid[i]).name=="stewart_link_ball")
    mj.mj_forward(m,d)
    inv = d.xmat[corps].reshape(3,3).T
    bille = solide(*geometrie(m,bille_id)).transform(np.c_[inv@d.geom_xmat[bille_id].reshape(3,3),1000*inv@(d.geom_xpos[bille_id]-d.xpos[corps])])
    resultats = {}
    for variante in ["inversee", "inversee-fraisee"]:
        p = pieces(variante)
        vis, nut, bras = p["vis_m3x18"], p["ecrou_frein_m3"], p["adaptateur"]
        lo, hi = vis.bounding_box()[2::3]
        assert abs(hi-lo-18)<1e-6
        assert abs(nut.bounding_box()[2]-10.25)<1e-6
        resultats[variante] = dict(depassement_filet_mm=round(hi-nut.bounding_box()[5],3),
                    volume_vis_dans_adaptateur_mm3=round(abs((vis^bras).volume()),7),
                    volume_ecrou_dans_bille_mm3=round(abs((nut^bille).volume()),7))
    # Les six pans restent contenus dans ce cylindre pour tout angle de serrage.
    # Rayon légèrement élargi pour que le polygone à 72 côtés contienne le cercle.
    rayon = (5.5/math.sqrt(3))/math.cos(math.pi/72)
    enveloppe = cyl(RAYON,0,rayon,10.25,14.25) - cyl(RAYON,0,1.5,10,15)
    noyau = cyl(RAYON,0,2.75,10.25,14.25) - cyl(RAYON,0,1.5,10,15)
    for phase, poses in np.load(BASE/"cycle.npz").items():
        rr, tt = [], []
        for q in poses:
            d.qpos[:] = q
            mj.mj_kinematics(m,d)
            inv = d.geom_xmat[g].reshape(3,3).T
            rr.append(inv @ d.xmat[corps].reshape(3,3))
            tt.append(1000*inv @ (d.xpos[corps]-d.geom_xpos[g]))
        res_phase = {}
        for nom, forme in [("enveloppe_exterieure", enveloppe), ("noyau_commun", noyau)]:
            res_phase[nom] = balayage(forme, oeil, np.array(rr), np.array(tt), bbox)
        # La pose 564 du réveil est le témoin coque/écrou de l'essai initial.
        temoins = {}
        for i in sorted({0,len(poses)-1,564} & set(range(len(poses)))):
            d.qpos[:] = poses[i]
            mj.mj_kinematics(m,d)
            inv = d.xmat[corps].reshape(3,3).T
            obstacle = coque.transform(np.c_[inv@d.geom_xmat[coque_id].reshape(3,3),
                                       1000*inv@(d.geom_xpos[coque_id]-d.xpos[corps])])
            temoins[i] = {}
            for variante in ["inversee", "inversee-fraisee"]:
                vis = pieces(variante)["vis_m3x18"]
                temoins[i][variante] = dict(jeu_vis_coque_mm=round(vis.min_gap(obstacle,20),4),
                              intersection_vis_coque_mm3=round(abs((vis^obstacle).volume()),6))
        res_phase["temoins_coque"] = temoins
        resultats[phase] = res_phase
    print(json.dumps(resultats,indent=2))
    (ICI/"controle-ecrou-inverse.json").write_text(json.dumps(resultats,indent=2)+"\n", encoding="utf-8")

if __name__=="__main__":
    controler()
