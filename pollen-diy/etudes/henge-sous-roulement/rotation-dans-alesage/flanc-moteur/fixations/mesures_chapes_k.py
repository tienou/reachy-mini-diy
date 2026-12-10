"""Mesurer au-delà du seuil de tri pour publier les jeux aux endroits critiques."""
from argparse import ArgumentParser

import numpy as np
from base_etude import ROOT, sauver
from champ import CACHE
from controle import balayage
from controle_montage_pollen import Maillage
from verifier import mj


def mesures(controle):
    m=mj.MjModel.from_xml_path(str(CACHE/(controle+".xml")));d=mj.MjData(m)
    dossier=ROOT/"build/analyse-chapes-K"/controle
    paires=[("bielle_3_haut","bielle_4_haut"),("bielle_4_bas","S4_adaptateur"),
            ("K_2_bas_tete","K_3_bas_tete"),("K_3_haut_ecrou","K_4_haut_ecrou"),
            ("S1_adaptateur","mg90s_stewart_1"),("bielle_1_haut","makermind")]
    paires.extend((f"bielle_{i}_{bout}","fil_option_dht22") for i in range(1,7) for bout in ("bas","tige","haut"))
    noms=sorted({n for paire in paires for n in paire})
    ids=[m.geom(n).id for n in noms]
    formes={n:Maillage(m,i) for n,i in zip(noms,ids)}
    resultats={}
    for phase,poses in np.load(dossier/"poses.npz").items():
        r,t=[],[]
        for q in poses:
            d.qpos[:]=q
            mj.mj_kinematics(m,d)
            r.append(d.geom_xmat[ids].reshape(-1,3,3).copy())
            t.append(d.geom_xpos[ids]*1000)
        r,t=np.array(r),np.array(t)
        for a,b in paires:
            i,j=noms.index(a),noms.index(b)
            inv=r[:,j].transpose(0,2,1)
            valeur=balayage(formes[a],formes[b],inv@r[:,i],(inv@(t[:,i]-t[:,j])[:,:,None])[:,:,0],
                            np.array(formes[b].bounding_box()),10.)
            if valeur is None or valeur["min_observe_mm"] is None:continue
            cle=a+" / "+b
            if cle not in resultats or valeur["min_borne_mm"]<resultats[cle]["min_borne_mm"]:
                resultats[cle]=dict(phase=phase,**valeur)
    sauver(dossier/"jeux-cibles.json",resultats)
    print({k:v["min_borne_mm"] for k,v in resultats.items()},flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("controle")
    mesures(cli.parse_args().controle)
