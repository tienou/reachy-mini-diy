"""Rejouer dans le pied K la boucle JR13 Ø2,8 mm du guide de lacet."""
import json
import numpy as np
from scipy.spatial.transform import Rotation
from controle_connecteurs import enveloppe
from routage_connecteurs import DEST,POSES,TORSO
from essai_bague import ROOT,HERE,Etude,geometrie,bvh,ecart,mj,fcl


def verifier():
    e=Etude(ROOT/"pollen-diy/scene-compact-k.xml")
    guide=np.load(ROOT/"simulation/guide-jr/lacet.npz")
    tables=guide["points_mm"].astype(float)
    petit=json.loads(DEST.with_name("terminaisons-mobiles.json").read_bytes())["JR13"]
    rayon=float(guide["rayon_mm"])
    with np.load(POSES) as seq:
        qs=np.concatenate(list(seq.values()))
    angles=np.rad2deg(qs[:,e.m.joint("yaw_body").qposadr.item()])
    zmax=tables[:,:,2].max()+rayon
    # Hauteur minimale de chaque solide articulé testé, sur toutes les poses.
    rr,tt=e.trace(qs)
    bords=[]
    for j,(obj,r,lo,hi) in enumerate(e.objets):
        rs=rr[:,j];centre=tt[:,j,2]+rs[:,2]@((hi+lo)/2)
        bords.append(float(np.min(centre-abs(rs[:,2])@((hi-lo)/2))-zmax))
    ref=mj.MjData(e.m);mj.mj_kinematics(e.m,ref)
    obs=[]
    for i in range(1,e.m.ngeom):
        if e.m.geom_group[i]==3 or e.m.geom_type[i] not in (mj.mjtGeom.mjGEOM_MESH,mj.mjtGeom.mjGEOM_BOX,mj.mjtGeom.mjGEOM_CYLINDER):
            continue
        n=e.m.geom(i).name or e.m.mesh(e.m.geom_dataid[i]).name
        if n.startswith(("suite_","cordon_")) or not (e.m.geom_bodyid[i]==e.torse.id or n=="bearing_6012zz"):
            continue
        v,f=geometrie(e.m,i);v=v@ref.geom_xmat[i].reshape(3,3).T+1000*ref.geom_xpos[i]
        if v[:,2].min()<zmax+8:
            obs.append((n,bvh(v,f)))
    meilleur=(100.,None,None)
    grille=np.linspace(angles.min(),angles.max(),int(np.ceil(np.ptp(angles)/.25))+1)
    for deg in grille:
        val=deg+90;i=int(np.floor(val));u=val-i
        p=(1-u)*tables[i]+u*tables[i+1]
        g=enveloppe(np.vstack([petit[-1],p]),rayon)
        cable=bvh(*g)
        r=Rotation.from_euler("z",deg,degrees=True).as_matrix()
        for n,o in obs:
            o.setTransform(fcl.Transform(r if n!="bearing_6012zz" else np.eye(3),np.zeros(3)))
            d=ecart(cable,o)
            if d<meilleur[0]:
                meilleur=(d,n,deg)
    rapport=dict(poses=len(qs),angle_deg=[float(angles.min()),float(angles.max())],pas_deg=.25,rayon_mm=rayon,
                 minimum_echantillonne=meilleur,borne_verticale_mecanisme_mm=min(bords),controle=[n for n,_ in obs])
    (HERE/"controle-boucle-jr13-k.json").write_text(json.dumps(rapport,ensure_ascii=False,indent=2),encoding="utf-8")
    print(meilleur,min(bords),flush=True)


if __name__=="__main__":
    verifier()
