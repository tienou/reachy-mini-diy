"""Contrôler sur les STL exportés les PF5 et leurs raccords au cours du cycle MG90S."""
import json
import numpy as np
from cao import M, union
from pf5 import NOMS, RACCORDS
from verifier import ICI, geometrie, mj, monde, solide

def controler():
    m = mj.MjModel.from_xml_path(str(ICI/"scene-fixations-options.xml"))
    d = mj.MjData(m)
    mj.mj_forward(m,d)
    def forme(nom):
        for i in range(1,m.ngeom):
            if (m.geom(i).name or m.mesh(m.geom_dataid[i]).name)==nom:
                v,f=geometrie(m,i)
                return solide(monde(d,i,v),f),m.geom_bodyid[i]
        raise KeyError(nom)
    obstacles={n:forme(n) for n in ("body_foot_3dprint","bearing_6012zz")}
    gabarits={n:forme(mesh) for n,mesh in NOMS.items()}
    pied=m.body("body_foot_3dprint").id
    assert all(parent==pied for _,parent in [*obstacles.values(),*gabarits.values()])
    torse=m.body("body_down_3dprint").id
    def repere():
        r=d.xmat[pied].reshape(3,3).T
        return r@d.xmat[torse].reshape(3,3),1000*r@(d.xpos[torse]-d.xpos[pied])
    r0,p0=repere()
    tr=json.loads((ICI/"passages-branches.json").read_text("utf8"))
    jeux={}; points_locaux={}; poids={}
    for nom,raccord in RACCORDS.items():
        t=next(t for t in tr if nom in (t["de"],t["vers"]))
        complet=np.array([t["sorties_prises_mm"][0],*t["points_mm"],t["sorties_prises_mm"][1]])
        if t["de"]!=nom:complet=complet[::-1]
        q=np.array(raccord)
        if not np.allclose(q,complet[:len(q)]):raise ValueError("Raccord différent du tracé livré "+nom)
        # Contrôler toute la branche, y compris les approches aux deux connecteurs.
        q = complet
        arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(complet,axis=0),axis=1))]
        # Le poids du torse dans la vue 3D croît avec l'abscisse curviligne depuis le pied.
        poids[nom]=arc[:len(q)]/arc[-1] if nom!="F1" else np.zeros(len(q))
        points_locaux[nom]=(q-p0)@r0
        # Polyèdre circonscrit au rayon du fil par mesure de l'apothème de la sphère.
        bille=M.sphere(1,32)
        mesh=bille.to_mesh64()
        a,b,c=np.moveaxis(mesh.vert_properties[mesh.tri_verts,:3],1,0)
        normales=np.cross(b-a,c-a)
        apotheme=np.min(abs(np.sum(a*normales,axis=1))/np.linalg.norm(normales,axis=1))
        bille=bille.scale(t["rayon_enveloppe_mm"]/apotheme)
        sections=[bille.translate(v) for v in q]
        volume=union(M.batch_hull([a,b]) for a,b in zip(sections,sections[1:]))
        jeux[nom]={n:volume.min_gap(o,15.) for n,(o,_) in obstacles.items()}
    rapport={"supports_mm":{k:{n:round(o.min_gap(g,15.),3) for n,(o,_) in obstacles.items()} for k,(g,_) in gabarits.items()},"phases":{}}
    with np.load(ICI.parent/"simulation/cycle_pollen.npz") as poses:
        for phase in ("descente","levee"):
            ecart={n:0. for n in RACCORDS}
            for q in poses[phase]:
                d.qpos[:]=q
                mj.mj_kinematics(m,d)
                r,p=repere()
                for n,pts in points_locaux.items():
                    delta=pts@(r-r0).T+p-p0
                    ecart[n]=max(ecart[n],np.max(np.linalg.norm(delta,axis=1)*poids[n]))
            rapport["phases"][phase]={"poses":len(poses[phase]),"raccords_mm":{
                n:{k:np.floor((v-ecart[n])*1000)/1000 for k,v in valeurs.items()} for n,valeurs in jeux.items()}}
    return rapport

if __name__=="__main__":
    r=controler()
    (ICI/"mesures-pf5.json").write_text(json.dumps(r,indent=2,ensure_ascii=False)+"\n","utf8")
    print(json.dumps(r,ensure_ascii=False))
    raise SystemExit(any(v<3 for g in r["supports_mm"].values() for v in g.values()) or
                     any(v<3 for phase in r["phases"].values() for g in phase["raccords_mm"].values() for v in g.values()))
