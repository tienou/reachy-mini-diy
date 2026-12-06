"""Contrôler la portée et l'avant-trou des 18 oreilles sur les maillages réimportés."""
import json
import numpy as np
from cao import cyl
from fixations import Montage, points
from verifier import ICI, geometrie, mj, monde, solide


def controler():
    ref=Montage()
    m=mj.MjModel.from_xml_path(str(ICI/"scene-fixations-options.xml"))
    d=mj.MjData(m);mj.mj_forward(m,d)
    maillages={}
    for i in range(1,m.ngeom):
        if m.geom_group[i]==3 or m.geom_dataid[i]<0:continue
        n=m.geom(i).name or m.mesh(m.geom_dataid[i]).name
        if n.startswith(("antenna_holder","platine_henge","contreplaque","body_foot")):
            v,f=geometrie(m,i);maillages[n]=solide(monde(d,i,v),f)
    resultat={}
    for n in ref.ids:
        if not n.startswith("mg90s_"):continue
        antenne="antenna" in n; pied=n.endswith("yaw")
        joint=n.split("_")[-1]+"_antenna" if antenne else "yaw_body" if pied else n.removeprefix("mg90s_")
        z=ref.d.joint(joint).xaxis.copy()*(-1 if antenne else 1)
        p=1000*ref.d.joint(joint).xanchor
        x=np.array([1.,0.,0.]) if pied else np.array([0.,0.,1.])
        x-=z*np.dot(x,z);x/=np.linalg.norm(x)
        r=np.column_stack([x,np.cross(z,x),z])
        s=ref.forme(n).transform(np.c_[r.T,-r.T@p])
        niveaux=np.unique(np.round(points(s)[:,2],3))
        for a,b in zip(niveaux,niveaux[1:]):
            if not 2.45<b-a<2.55:continue
            trous=[(l.min(0)+l.max(0))/2 for l in s.slice((a+b)/2).to_polygons() if np.allclose(np.ptp(l,axis=0),2.2,atol=.12)]
            if len(trous)==2:break
        else:raise ValueError(n)
        resultat[n]=[]
        for x,y in trous:
            face=cyl(x,y,2.1,a-.10,a-.02)-cyl(x,y,1.30,a-.12,a)
            face=face.transform(np.c_[r,p])
            h=max(maillages,key=lambda nom:(maillages[nom]^face).volume())
            taux=(maillages[h]^face).volume()/face.volume()
            foret=cyl(x,y,.76,a-4.9,a-.01).transform(np.c_[r,p])
            obstruction=(maillages[h]^foret).volume()
            resultat[n].append({"support":h,"portee_pct":round(100*taux,1),"obstruction_avant_trou_mm3":round(obstruction,4)})
            if taux<.98 or obstruction>.01:raise ValueError((n,h,taux,obstruction))
    if sum(map(len,resultat.values()))!=18:raise ValueError("18 oreilles attendues")
    (ICI/"mesures-fixations-mg90s.json").write_text(json.dumps(resultat,indent=2)+"\n","utf-8")
    print("18 portées et avant-trous contrôlés sur 9 MG90S")


if __name__=="__main__":
    controler()
