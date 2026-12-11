"""Décaler les deux voies dans le faisceau et choisir la sortie de tête."""
import json
import numpy as np
from essai_bague import ROOT, Etude, bvh, ecart, geometrie, mj
from controle_connecteurs import enveloppe
from routage_connecteurs import DEST
from raccords_mobiles import FICHIER


def raccords_col():
    e=Etude(ROOT/"pollen-diy/scene-compact-k.xml")
    torso=json.loads(DEST.read_bytes())
    tete=json.loads(FICHIER.read_bytes())
    mobiles=np.load(ROOT/"pollen-diy/pieces/atelier-k/mouvements-compact.npz")
    d=mj.MjData(e.m);d.qpos[:]=mobiles["descente"][0];mj.mj_kinematics(e.m,d)
    col=mobiles["cable_descente"][0]
    def normale(i,corps):
        b=d.body(corps);neutre=e.d.body(corps)
        delta=(col[1]-col[0]) if i==0 else (col[-1]-col[-2])
        t=delta@b.xmat.reshape(3,3)@neutre.xmat.reshape(3,3).T
        t/=np.linalg.norm(t)
        n=np.array([0.,1.,0.])-t*t[1]
        return n/np.linalg.norm(n)
    surfaces={}
    for i in range(1,e.m.ngeom):
        if e.m.geom_type[i]!=mj.mjtGeom.mjGEOM_MESH or e.m.geom_group[i]==3 or e.m.geom_bodyid[i]!=e.d.body("xl_330").id:
            continue
        n=e.m.geom(i).name or e.m.mesh(e.m.geom_dataid[i]).name
        if n.startswith("terminaison_"):
            continue
        v,f=geometrie(e.m,i)
        surfaces[n]=bvh(v@e.d.geom_xmat[i].reshape(3,3).T+1000*e.d.geom_xpos[i],f)
    for n,signe,cote in (("JR15",1,"left"),("JR17",-1,"right")):
        route=np.array(torso[n])
        ancre=route[-1].copy()
        # Place pour deux nappes de 2,05 mm d'épaisseur dans le diamètre de 9 mm.
        route+=signe*1.17*normale(0,"body_down_3dprint")*np.exp(-np.linalg.norm(route-ancre,axis=1)[:,None]/8.)
        torso[n]=route.round(5).tolist()
        p=np.array(tete[n]);p[0]+=signe*1.17*normale(-1,"xl_330")
        a,b=p[[0,-1]]
        # La bride imprimée et la nappe sont des géométries distinctes.
        # Conserver la sortie nominale du moteur pendant l'essai de dégagement.
        excl={"mg90s_antenna_"+cote,"antenna_holder_"+cote[0]+"_3dprint"}
        fixes=[g for k,g in surfaces.items() if k not in excl]
        best=None
        u=np.linspace(0,1,39)[:,None]
        for x in (-7,-12,-17,-22,-27,-32):
            for z in (218,222,226,230,234):
                for ex in (-8,-17,-24):
                    c=np.array([x,a[1]+signe*12,z]);d2=np.array([ex,b[1]-signe*4,z])
                    q=(1-u)**3*a+3*u*(1-u)**2*c+3*u**2*(1-u)*d2+u**3*b
                    obj=bvh(*enveloppe(q,0,n))
                    jeu=min(ecart(obj,g) for g in fixes)
                    if best is None or jeu>best[0]:
                        best=(jeu,q)
        tete[n]=best[1].round(5).tolist()
        print(n,best[0],flush=True)
    for out,rr in ((FICHIER,tete),(DEST,torso)):
        out.write_text(json.dumps(rr,separators=(",",":"))+"\n",encoding="utf-8")


if __name__=="__main__":
    raccords_col()
