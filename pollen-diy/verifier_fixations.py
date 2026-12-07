"""Rejouer les MG90S et mesurer la matière réellement ajoutée sur les STL exportés."""
import argparse
import json
from pathlib import Path
import numpy as np
from fixations import Montage
from verifier import geometrie, mj, solide, verifier


def mesurer(pas=8):
    source=Montage()
    poses=[]; repos=[]; bilan={}
    m,neutre,dodo=verifier(poses,True,"scene-fixations-options.xml",bilan,repos,pose_video=True)
    d=mj.MjData(m)
    mj.mj_forward(m,d)
    poses=np.asarray([*poses[::pas],neutre,dodo,*repos[::15]])
    def nom(i):
        return m.geom(i).name or m.mesh(m.geom_dataid[i]).name
    cibles={i:solide(*geometrie(m,i)) for i in range(1,m.ngeom) if m.geom_group[i]!=3}
    ajouts={}
    for i,local in cibles.items():
        n=nom(i)
        if n.startswith(("patte-hp-", "platine-amovible-fusible-")) or n in ("cartouche-usbc-pd","bride-cartouche-pd","insert-jack-35-m6","jack-audio-volume-reserve","voyant-3mm-reserve","bascule-volume-reserve","coupure-generale-2814","coupure-servos-2815","porte-fusible-lame-reserve","porte-fusible-servos-reserve"):
            ajouts[i]=local
            continue
        if n not in ("platine_henge_servo","contreplaque_henge_servo","body_foot_3dprint",
                     "body_down_3dprint","body_top_3dprint","lens_cap_d40_3dprint","antenna_holder_l_3dprint","antenna_holder_r_3dprint"):
            continue
        r=d.geom_xmat[i].reshape(3,3).T
        natif=source.forme(n).transform(np.c_[r,-1000*r@d.geom_xpos[i]])
        # Éliminer les lamelles de quantification entre deux exports STL
        # pour conserver les boîtes englobantes des véritables renforts.
        from cao import union
        ajouts[i]=union([p for p in (local-natif).decompose() if p.volume()>.03])
    collisions={}
    fixes=set()
    boites={i:np.array(a.bounding_box()) for i,a in ajouts.items()}
    volumes={j:np.array(a.bounding_box()) for j,a in cibles.items()}
    for q in poses:
        d.qpos[:]=q
        mj.mj_kinematics(m,d)
        for i,ajout in ajouts.items():
            r=d.geom_xmat[i].reshape(3,3).T
            for j,cible in cibles.items():
                if i==j or (i,j) in fixes:continue
                if m.geom_bodyid[i]==m.geom_bodyid[j]:fixes.add((i,j))
                cle=nom(i)+"/"+nom(j)
                if cle in collisions: continue
                rotation=r@d.geom_xmat[j].reshape(3,3)
                origine=1000*r@(d.geom_xpos[j]-d.geom_xpos[i])
                b=volumes[j]
                centre=origine+rotation@((b[:3]+b[3:])/2)
                etendue=np.abs(rotation)@((b[3:]-b[:3])/2)
                a=boites[i]
                if np.any(centre+etendue<a[:3]) or np.any(centre-etendue>a[3:]):continue
                autre=cible.transform(np.c_[rotation,origine])
                if ajout.min_gap(autre,.03)>=.029:continue
                v=abs((ajout^autre).volume())
                if v>.1: collisions[cle]=round(v,2)
    bilan["poses_controle_additions"]=len(poses)
    bilan["interferences_mm3_premier_contact"]=collisions
    return bilan


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--pas",type=int,default=8)
    p.add_argument("--rapport",type=Path,required=True)
    args=p.parse_args()
    if args.pas<1:p.error("pas strictement positif")
    resultat=mesurer(args.pas)
    args.rapport.write_text(json.dumps(resultat,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(resultat["interferences_mm3_premier_contact"],flush=True)
    raise SystemExit(bool(resultat["interferences_mm3_premier_contact"]))
