"""Tester 3 et 5 mm de rehausse en séparant le Pi et le Henge, sans ajouter d'étage."""
import json
import os
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from scipy import ndimage, optimize, signal
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

import compartiment_bas as bas
from compartiment_bas import fixe,geom,charger,boite,union
from profil_s1 import lire_stl

OUT=bas.OUT.parent/"petite-rehausse"
ORIG=np.array([-80.,-80.,0.]); PAS=2.; DIM=(81,81,78)
EXCLUS={*bas.PI,*bas.HENGE,*bas.SUPPORTS,bas.COQUE,bas.etude.ref.COQUE,
        "body_foot_3dprint/body_foot_3dprint"}
P=bas.etude.ref.base.precedent


def ecrire(nom,d):
    (OUT/nom).write_text(json.dumps(d,indent=2,ensure_ascii=False),"utf8")


def nuage(s):
    return np.vstack([P.nuage(s,1.1),P.interieur(s)])


def implantables(c):
    pi=bas.normaliser(c,bas.PI,"pi4_ports",np.zeros(3))
    h=bas.normaliser(c,bas.HENGE,"henge",np.zeros(3))
    # Réserves au-delà des fiches ; la suite du chemin dépend de l'implantation.
    for y in (0,10,20):
        pi[f"USB {y}"]=bas.enveloppe([[25.5,y,0],[34.5,y,0]],2)
    pi["USB-C 5 V"]=bas.enveloppe([[-65,-38,-4],[-65,-47,-4]],2.4)
    pi["GPIO départ"]=bas.enveloppe([[-43,27,0],[-43,34,0]],2)
    for nom,x,y,r in (("entrée",35,0,2.5),("F2",-35,-5,2.8),("Pi",-35,5,2.4)):
        h[nom]=bas.enveloppe([[x,y,0],[x+np.sign(x)*10,y,0]],r)
    return {"Pi":union(pi.values()),"Henge":union(h.values())}


def modele(c, exclus_supplementaires=()):
    haut=np.zeros(DIM,bool);pied=haut.copy(); obstacles={}
    z46=bas.etude.ref.base.mono.CAO.parent/"build"/"variante-46-pleine"
    for g in c.geoms:
        n=c.names[g]
        if n in EXCLUS or n in exclus_supplementaires: continue
        dans_pied=c.m.geom_bodyid[g]==c.m.body("body_foot_3dprint").id
        terrain=pied if dans_pied else haut
        forme=c.shapes[g]
        # La géométrie des deux cartouches 46 x 10 et du plateau de ce montage
        # est exprimée dans le repère du pied, en millimètres.
        fichier=n.split("/")[-1]
        if fichier=="body_turning_3dprint": fichier+="-equipe"
        remplacement=z46/(fichier+".stl")
        substitut=dans_pied and remplacement.exists() and ("fusible" in n or "turning" in n or "bride-cartouche" in n)
        if substitut: forme=lire_stl(remplacement)
        pts=nuage(forme) if "3dprint" not in n else P.nuage(forme,1)
        poses=[]
        for rs,ts in c.phases.values():
            rs=rs[:,g];ts=ts[:,g]
            mobile=not substitut and (np.ptp(ts,0).max()>.02 or np.ptp(rs,0).max()>.001)
            for i in np.linspace(0,len(ts)-1,37,dtype=int) if mobile else [0]:
                r=np.eye(3) if substitut else rs[i]
                t=np.zeros(3) if substitut else ts[i]
                ix=np.rint((pts@r.T+t-ORIG)/PAS).astype(int)
                ix=ix[((ix>=0)&(ix<DIM)).all(1)]
                terrain[tuple(ix.T)]=1
                poses.append(forme.transform(np.c_[r,t]))
            if not mobile: break
        obstacles[n]=(dans_pied,poses)
    shells=[fixe(c,n) for n in (bas.COQUE,bas.etude.ref.COQUE,"body_foot_3dprint/body_foot_3dprint")]
    return haut,pied,obstacles,shells


def terrain(haut,pied,shells,h,sous_pied=False):
    # L'électronique peut profiter de tout le volume intérieur. Les anciens
    # bossages sont omis à ce stade. Une position retenue doit ensuite les respecter.
    xy=np.moveaxis(np.indices(DIM[:2]),0,-1).reshape(-1,2)*PAS+ORIG[:2]
    ext=np.ones(DIM,bool)
    for k in range(DIM[2]):
        z=k*PAS
        if z<2: continue
        coupe=z if z<=bas.Z else max(bas.Z,z-h)
        contours=[poly for i,s in enumerate(shells) for poly in s.slice(z if i==2 else coupe).to_polygons()]
        if not contours: continue
        v=np.vstack(contours)
        if len(v)<4:continue
        plans=ConvexHull(v).equations
        ext[:,:,k]=((xy@plans[:,:2].T+plans[:,2]).max(1)>-2).reshape(DIM[:2])
        if sous_pied and z<=45+h:
            ext[:,:,k]=(np.linalg.norm(xy,axis=1)>75.5).reshape(DIM[:2])
    if sous_pied:
        pied=ndimage.shift(pied.astype("float32"),(0,0,h/PAS),order=1,prefilter=False)>.1
    mask=ext|pied|(ndimage.shift(haut.astype("float32"),(0,0,h/PAS),order=1,prefilter=False)>.1)
    return (ndimage.distance_transform_edt(~mask)-ndimage.distance_transform_edt(mask)).astype("float32")*PAS


def chercher(champ,objet):
    points=nuage(objet)
    centre=(points.min(0)+points.max(0))/2; points=points-centre
    pts=bas.etude.compacter(points,1.7)
    coarse=champ[::2,::2,::2]
    xyz=np.moveaxis(np.indices(coarse.shape),0,-1)*2*PAS+ORIG
    zones=[(xyz[...,2]>=a)&(xyz[...,2]<b)&(xyz[...,0]*sx>=0)&(xyz[...,1]*sy>=0)
           for a,b in ((6,24),(24,49),(49,88),(88,143)) for sx,sy in ((1,1),(-1,1),(-1,-1),(1,-1))]
    seeds=[(np.inf,None)]*len(zones)
    angles=list(Rotation.create_group("O"))+list(Rotation.random(168,random_state=20261209))
    angles+=list(Rotation.from_euler("z",np.arange(0,360,10)[:,None],degrees=True))
    for rot in angles:
        idx=np.unique(np.rint(pts@rot.as_matrix().T/(2*PAS)).astype(int),axis=0)
        rad=np.abs(idx).max(0); noyau=np.zeros(2*rad+1,dtype="float32");noyau[tuple((idx+rad).T)]=1
        padded=np.pad(np.maximum(4-coarse,0)**2,tuple((r,r) for r in rad),constant_values=144)
        cout=signal.correlate(padded,noyau,method="fft",mode="valid")/len(idx)
        for i,z in enumerate(zones):
            pt=np.unravel_index(np.argmin(np.where(z,cout,np.inf)),cout.shape)
            if cout[pt]<seeds[i][0]: seeds[i]=(cout[pt],(xyz[pt],rot))
    solutions=[];fine=bas.etude.compacter(points,2.55)
    for _,(p,r) in seeds:
        def place(x):
            return (Rotation.from_rotvec(np.radians(x[3:]))*r).as_matrix(),p+x[:3]
        def cout(x):
            rot,t=place(x)
            d=ndimage.map_coordinates(champ,((fine@rot.T+t-ORIG)/PAS).T,order=1,cval=-16,prefilter=False)
            manques=np.maximum(3.9-d,0);return .55*manques.max()+np.mean(np.sort(manques)[-max(1,len(d)//14):])
        res=optimize.minimize(cout,np.zeros(6),method="Powell",bounds=[(-10,10)]*3+[(-30,30)]*3,
                              options=dict(maxiter=14,xtol=.06,ftol=.002))
        rot,t=place(res.x)
        solutions.append(dict(t=(t-rot@centre).tolist(),q=Rotation.from_matrix(rot).as_quat().tolist(),score_grille=float(res.fun)))
    return solutions


def classer(obj,candidats,h,obstacles,sous_pied=False):
    sols=[]
    for s in candidats:
        o=obj.transform(np.c_[Rotation.from_quat(s["q"]).as_matrix(),s["t"]])
        b=np.array(o.bounding_box())
        pertes={}
        for n,(bas_,positions) in obstacles.items():
            off=np.array([0,0,0 if bas_ and not sous_pied else h]); piece=o.translate(-off)
            for obstacle in positions[::max(1,len(positions)//12)]:
                bb=np.array(obstacle.bounding_box())+np.tile(off,2)
                if np.any(np.maximum(b[:3]-bb[3:],bb[:3]-b[3:])>3.1): continue
                jeu=piece.min_gap(obstacle,3.1)
                if jeu>=3.03: continue
                vol=abs((piece^obstacle).volume()) if jeu==0 else 0
                avant=pertes.get(n,[3.1,0])
                pertes[n]=[min(jeu,avant[0]),max(vol,avant[1])]
        deficits=[3.03-g+v**(1/3) for g,v in pertes.values()]
        sols.append((dict(**s,score=max(deficits,default=0)+.10*sum(deficits),ecarts=pertes),o))
    return sorted(sols,key=lambda t:t[0]["score"])


def main():
    OUT.mkdir(exist_ok=True)
    if sys.argv[1:2]==["bilan"]:
        c=charger(bas.SOURCE)
        pieces=implantables(c)
        shells=[fixe(c,n) for n in (bas.COQUE,bas.etude.ref.COQUE,"body_foot_3dprint/body_foot_3dprint")]
        for arg in sys.argv[2:]:
            h=int(arg.split("-")[0])
            coutours={}
            groupes={}
            for nom,obj in pieces.items():
                poses=json.loads((OUT/f"{arg}-{nom}.json").read_bytes())
                for pose in poses:
                    rot=Rotation.from_quat(pose["q"]).as_matrix()
                    pts=P.nuage(obj,1.0)@rot.T+pose["t"]
                    dz=np.rint(pts[:,2]).astype(int)
                    jeu=pts[:,2].min()-2
                    for z in np.unique(dz):
                        if z not in coutours:
                            coupe=z if z<=bas.Z else max(bas.Z,z-h)
                            polys=[p for i,s in enumerate(shells) for p in s.slice(z if i==2 else coupe).to_polygons()]
                            coutours[z]=ConvexHull(np.vstack(polys)).equations if polys else None
                        plan=coutours[z]
                        xy=pts[dz==z,:2]
                        if arg.endswith("-pied") and z<=45+h:
                            marge=75.5-np.linalg.norm(xy,axis=1).max()
                        elif plan is None:
                            marge=-10
                        else:
                            marge=-(xy@plan[:,:2].T+plan[:,2]).max()-2
                        jeu=min(jeu,marge)
                    pose["marge_enveloppe_mm"]=round(float(jeu),2)
                    if jeu<3:pose["ecarts"]["enveloppe exterieure moins paroi de 2 mm"]=[jeu,0]
                groupes[nom]=poses
            paires=[]
            for _,i,j,d in json.loads((OUT/f"{arg}-paires.json").read_bytes()):
                pi,henge=groupes["Pi"][i],groupes["Henge"][j]
                def manque(p):
                    return max((3-g+v**(1/3) for g,v in p["ecarts"].values()),default=0)
                k=max(manque(pi),manque(henge),3-d)+.05*(manque(pi)+manque(henge))
                paires.append((k,i,j,d))
            k,i,j,d=min(paires)
            ecrire(f"{arg}-bilan.json",dict(Pi=groupes["Pi"][i],Henge=groupes["Henge"][j],jeu_entre_appareils=d))
        return
    if sys.argv[1:2]==["cycle"]:
        for argument in sys.argv[2:]:
            h=int(argument)
            dest=OUT/f"cycle-{h}"
            dest.mkdir(exist_ok=True)
            xml=ET.parse(bas.SOURCE/"robot.xml")
            for asset in xml.findall("./asset/*[@file]"):
                asset.set("file",Path(os.path.relpath(bas.SOURCE/asset.get("file"),dest)).as_posix())
            torse=xml.find(".//body[@name='body_down_3dprint']")
            pos=np.fromstring(torse.get("pos"),sep=" ")
            pos[2]+=h/1000
            torse.set("pos"," ".join(map(str,pos)))
            xml.write(dest/"robot.xml",encoding="utf-8")
            shutil.copyfile(bas.SOURCE/"scene.xml",dest/"scene.xml")
            poses,rest,bilan=[],[],{}
            bas.verifier(poses,True,str((dest/"scene.xml").resolve()),bilan,rest,pose_video=True)
            i,j=bilan["debut_descente"],bilan["debut_reveil"]
            np.savez(dest/"cycle-essai.npz",descente=poses[i:j],repos=rest,reveil=poses[j:])
            ecrire(f"cycle-{h}.json",bilan)
        return
    c=charger(bas.SOURCE); pieces=implantables(c)
    haut,pied,obs,shells=modele(c)
    for argument in sys.argv[1:]:
        h=int(argument.split("-")[0]);sous_pied=argument.endswith("-pied")
        champ=terrain(haut,pied,shells,h,sous_pied); rangs={}
        for n,objet in pieces.items():
            candidats=chercher(champ,objet)
            rangs[n]=classer(objet,candidats,h,obs,sous_pied)
            ecrire(f"{argument}-{n}.json",[s for s,_ in rangs[n]])
        paires=[]
        for i,(p,pi) in enumerate(rangs["Pi"]):
            for j,(g,henge) in enumerate(rangs["Henge"]):
                gap=pi.min_gap(henge,6.)
                cout=max(p["score"],g["score"],max(0,3.03-gap))+.12*(p["score"]+g["score"])+max(0,3.03-gap)
                paires.append((cout,i,j,gap))
        ecrire(f"{argument}-paires.json",sorted(paires))
        print(h,sorted(paires)[0],rangs["Pi"][0][0]["ecarts"],flush=True)


if __name__=="__main__":main()
