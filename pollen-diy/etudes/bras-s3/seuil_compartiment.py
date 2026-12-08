"""Dimensionner le compartiment tournant sur la dernière géométrie à six bielles."""
import json
import os
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET

import numpy as np
from scipy import ndimage, optimize
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
import manifold3d as md

import fil_huit_mm as fil
import implantation_neuf_mm as neuf
from inclinaison_centrale import bas, equipement, fils, matrice, recherche

REF=neuf.OUT/"six-carters"
OUT=bas.OUT/"seuil"
ARCH=fil.ETUDE.parent/"compartiment-bas"
PI="pi-axial"
HENGE="henge-axial"
ANCIENS={neuf.BASE,*bas.HENGE,fil.FIL,bas.COQUE}
PLANCHER=bas.FOND+bas.PAROI
LARGEUR=161


def lire(p):
    return json.loads(p.read_bytes())


def carte_pi(c):
    # Fiches USB-A et USB-C en place, départs rectilignes de 9 mm issus
    # du modèle de compartiment. Le fil DHT22 est reconstruit jusqu'au GPIO.
    return recherche.implantables(c)["Pi"]


def nom_etage(h):
    return OUT/f"{PI}-{h:g}"


def section(c):
    coque=bas.fixe(c,bas.COQUE)
    limite=max(coque.slice(bas.Z).to_polygons(),key=lambda p:np.ptp(p[:,0]))
    return md.CrossSection([limite]), -ConvexHull(limite).equations[:,2].max()-bas.PAROI


def obstacles_grille(c):
    # Deux champs repérés séparément pour conserver le pied et relever le torse.
    masks=[np.zeros((LARGEUR,LARGEUR,126),bool) for _ in range(2)]
    pied=c.m.body("body_foot_3dprint").id
    for g in c.geoms:
        if c.names[g] in ANCIENS:
            continue
        idx=int(c.m.geom_bodyid[g]!=pied)
        obj=c.shapes[g]
        pts=recherche.nuage(obj)
        for rs,ts in c.phases.values():
            rs,ts=rs[:,g],ts[:,g]
            mobile=np.ptp(ts,axis=0).max()>.01 or np.ptp(rs,axis=0).max()>.0001
            for i in np.linspace(0,len(ts)-1,min(len(ts),39),dtype=int) if mobile else [0]:
                ijk=np.rint(pts@rs[i].T+ts[i]+[80,80,0]).astype(int)
                ijk=ijk[((ijk>=0)&(ijk<masks[idx].shape)).all(axis=1)]
                masks[idx][tuple(ijk.T)]=True
            if not mobile:
                break
    return [ndimage.distance_transform_edt(~mask).astype("float32") for mask in masks]


def points_repartis(obj,n):
    pts=recherche.nuage(obj)
    pts=bas.etude.compacter(pts,1.7)
    d=np.full(len(pts),np.inf)
    i=np.abs(pts).sum(1).argmax()
    resultat=[]
    for _ in range(n):
        resultat.append(pts[i])
        d=np.minimum(d,np.sum((pts-pts[i])**2,axis=1))
        i=d.argmax()
    return np.array(resultat)


def positions(obj,champs,h,rayon):
    pts=points_repartis(obj,110)
    verts=np.array(obj.to_mesh().vert_properties[:,:3],dtype=float)
    centre=np.mean(np.reshape(obj.bounding_box(),(2,3)),axis=0)
    coque=verts[ConvexHull(verts[:,:2]).vertices]
    centres=np.mgrid[-56:57:3,-56:57:3].reshape(2,-1).T
    candidats=[]
    for envers in (0,180):
        for angle in range(0,360,4):
            rot=Rotation.from_euler("ZY",[angle,envers],degrees=True)
            sommets=rot.apply(verts-centre)
            bas_z=PLANCHER+3.035-sommets[:,2].min()
            haut_z=bas.Z+h-bas.PAROI-3.035-sommets[:,2].max()
            if haut_z<bas_z:
                continue
            bord=rot.apply(coque-centre)[:,:2]
            rmax=np.sqrt(np.max(np.sum((centres[:,None]+bord)**2,axis=2),axis=1))
            valides=rmax<rayon-3.1
            for z in np.unique(np.linspace(bas_z,haut_z,3)):
                xy=centres[valides]
                d=rayon-rmax[valides]
                for p in rot.apply(pts-centre)+[80,80,z]:
                    if not len(xy):
                        break
                    ij=xy+np.rint(p[:2]).astype(int)
                    for j,champ in enumerate(champs):
                        k=round(p[2]-(h-9)*j)
                        d=np.minimum(d,champ[ij[:,0],ij[:,1],k])
                    keep=d>=3.0
                    xy,d=xy[keep],d[keep]
                for coord,dist in zip(xy,d):
                    pivot=np.r_[coord,z]
                    candidats.append((float(dist),dict(q=rot.as_quat().tolist(),t=(pivot-rot.apply(centre)).tolist()),pivot))
    return sorted(candidats,key=lambda t:-t[0])


def chercher(hauteurs):
    c=bas.charger(REF)
    source=bas.charger(bas.SOURCE)
    _,rayon=section(source)
    cache=OUT/"champs.npz"
    if not cache.exists():
        np.savez(cache,*obstacles_grille(c))
    with np.load(cache) as f:
        champs=[f[k] for k in f.files]
    objets=[carte_pi(source),equipement(source,HENGE)]
    for h in hauteurs:
        options=[positions(o,champs,h,rayon) for o in objets]
        print(h,[len(v) for v in options],flush=True)
        if not all(options):
            continue
        # Conserver des positions et orientations distinctes au classement.
        def diverses(liste):
            vues=set()
            for score,p,pivot in liste:
                cle=(*np.rint(pivot/4),*np.rint(np.array(p["q"])*8))
                if cle in vues:
                    continue
                vues.add(cle)
                yield score,p,pivot
        pi=list(diverses(options[0]))
        henge=list(diverses(options[1]))
        hxy=np.array([v[2][:2] for v in henge])
        hscore=np.array([v[0] for v in henge])
        formes={}
        best=0
        for sa,pa,centre in pi:
            if sa<=best: break
            a=objets[0].transform(matrice(pa))
            ids=np.flatnonzero((hscore>best)&(np.linalg.norm(hxy-centre[:2],axis=1)>38))
            # Examiner d'abord les deux cartes les plus écartées sur le disque.
            ids=ids[np.argsort(-np.linalg.norm(hxy[ids]-centre[:2],axis=1))]
            for i in ids:
                sb,pb,_=henge[i]
                if sb<=best:continue
                if i not in formes:formes[i]=objets[1].transform(matrice(pb))
                score=min(sa,sb,a.min_gap(formes[i],12.))
                if score>max(3.08,best):
                    best=score
                    choix={PI:pa,HENGE:pb}
                if best>3.7: break
            if best>3.7: break
        if best:
            dest=nom_etage(h)
            dest.mkdir(exist_ok=True)
            fils.enregistrer(dest/"choix.json",choix)
            print("paire",h,best,flush=True)
            return


def ouverture_mecanisme(c):
    """Projeter les réserves du mécanisme à hauteur du couvercle, repère à +9."""
    grille=np.zeros((161,161),bool)
    for g in c.geoms:
        if c.names[g] in ANCIENS or c.m.geom_bodyid[g]==c.m.body("body_foot_3dprint").id:
            continue
        pts=recherche.nuage(c.shapes[g])
        for rs,ts in c.phases.values():
            rs,ts=rs[:,g],ts[:,g]
            mobile=np.ptp(ts,axis=0).max()>.01 or np.ptp(rs,axis=0).max()>.0001
            for i in np.linspace(0,len(ts)-1,min(len(ts),35),dtype=int) if mobile else [0]:
                p=pts@rs[i].T+ts[i]
                p=p[(p[:,2]>bas.Z+9-bas.PAROI-5)&(p[:,2]<bas.Z+9+5)]
                ij=np.rint(p[:,:2]+80).astype(int)
                ij=ij[((ij>=0)&(ij<161)).all(axis=1)]
                grille[tuple(ij.T)]=1
            if not mobile:break
    rectangles=[]
    for x,row in enumerate(ndimage.distance_transform_edt(~grille)<5.4):
        bounds=np.flatnonzero(np.diff(np.r_[False,row,False]))
        for a,b in bounds.reshape(-1,2):
            rectangles.append(md.CrossSection.square([1,b-a]).translate((x-80.5,a-80.5)))
    return md.CrossSection.batch_boolean(rectangles,md.OpType.Add)


def ajuster(hauteurs):
    """Affiner simultanément les deux poses, parois, mécanisme et rayons de sortie."""
    c=bas.charger(bas.SOURCE)
    objs=[carte_pi(c),equipement(c,HENGE)]
    pts=[points_repartis(o,200) for o in objs]
    sommets=[np.array(o.to_mesh().vert_properties[:,:3])[ConvexHull(o.to_mesh().vert_properties[:,:2]).vertices] for o in objs]
    _,rayon=section(c)
    with np.load(OUT/"champs.npz") as f:
        champs=[f[k] for k in f.files]
    for h in hauteurs:
        seeds=[]
        def formes(x,miroir):
            alpha=np.radians(x[0])
            R=np.array([[np.cos(alpha),-np.sin(alpha)],[np.sin(alpha),np.cos(alpha)]])
            trans=[R@x[1:3],R@x[3:5]]
            rs=[Rotation.from_euler("ZY",[x[0],180*miroir],degrees=True),Rotation.from_euler("z",x[0]+x[5],degrees=True)]
            zz=[PLANCHER+9+3.035,PLANCHER+10+3.035]
            return rs,[np.r_[t,z] for t,z in zip(trans,zz)]
        def cout(x,miroir):
            rs,ts=formes(x,miroir)
            a,b=[r.apply(p)+t for r,p,t in zip(rs,pts,ts)]
            marges=[]
            for p,r,t,s in zip([a,b],rs,ts,sommets):
                bord=rayon-np.linalg.norm((r.apply(s)+t)[:,:2],axis=1).max()
                marges.append(np.array([bord]))
                for j,champ in enumerate(champs):
                    ids=(p+[80,80,-j*(h-9)]).T
                    marges.append(ndimage.map_coordinates(champ,ids,order=1,prefilter=False,cval=0))
            local=rs[1].inv().apply(a-ts[1])
            def distance_box(half):
                delta=np.abs(local)-half
                return np.linalg.norm(np.maximum(delta,0),axis=1)+np.minimum(np.max(delta,axis=1),0)
            marges.extend([distance_box([32,19,9.5]),distance_box([35,8,10]),distance_box([47.8,7.8,2.8])])
            defauts=np.maximum(5.-np.concatenate(marges),0)
            return defauts.max()+np.sqrt(np.mean(defauts**2))
        for flip in range(2):
            for a in range(0,360,5):
                for cote in (-1,1):
                    for b in (-15,0,15):
                        x=np.array([a,(-1 if flip else 1)*18,cote*18,0,-cote*43,b],float)
                        seeds.append((cout(x,flip),flip,x))
        optimum=None
        comptes=0
        for _,flip,x in sorted(seeds,key=lambda v:v[0])[:80]:
            delta=np.array([22.,20.,16.,20.,12.,32.])
            res=optimize.minimize(cout,x,args=(flip,),method="Powell",bounds=list(zip(x-delta,x+delta)),
                                  options=dict(maxiter=14,xtol=.05,ftol=.002))
            rs,ts=formes(res.x,flip)
            p=[dict(q=r.as_quat().tolist(),t=t.tolist()) for r,t in zip(rs,ts)]
            out=[o.transform(matrice(v)) for o,v in zip(objs,p)]
            mur=min(rayon-np.linalg.norm(np.asarray(o.to_mesh().vert_properties[:,:2]),axis=1).max() for o in out)
            entre=out[0].min_gap(out[1],12)
            if min(entre,mur)<3.05:continue
            comptes+=1
            if optimum is None or res.fun<optimum[0]:
                optimum=(res.fun,p)
            if res.fun<.65:break
        print("rehausse, candidats, score",h,comptes,optimum and optimum[0],flush=True)
        if optimum is not None:
            dest=nom_etage(h)
            dest.mkdir(exist_ok=True)
            fils.enregistrer(dest/"choix-ajuste.json",dict(zip([PI,HENGE],optimum[1])))
            if not (dest/"choix.json").exists():
                shutil.copyfile(dest/"choix-ajuste.json",dest/"choix.json")
            return


def virole(c,h,ext):
    brut=(ext-ext.offset(-bas.PAROI)).extrude(h).translate([0,0,bas.Z])
    pololu=bas.fixe(c,"coupure-servos-2815").translate([0,0,h-9])
    reserve=pololu.hull().minkowski_sum(bas.M.sphere(3.38,32))
    fraisable=ext.offset(-1.50).extrude(h).translate([0,0,bas.Z])
    return brut-(reserve^fraisable)


def construire(h,avec_fil):
    dest=nom_etage(h)
    poses=lire(dest/"choix.json")
    source=bas.charger(bas.SOURCE)
    c=bas.charger(REF)
    ext,_=section(source)
    interne=ext.offset(-bas.PAROI)
    parois=virole(c,h,ext)
    coque=bas.fixe(source,bas.COQUE)
    adaptation=lire(dest/"plancher.json") if (dest/"plancher.json").exists() else {}
    fond=bas.FOND-adaptation.get("descente_mm",0.)
    ouverture=adaptation.get("rayon_ouverture_mm",40.)
    contour_fond=max(coque.slice(fond).to_polygons(),key=lambda p:np.ptp(p[:,0]))
    # L'ouverture centrale dégage l'enveloppe de rotation des deux porte-fusibles.
    sol=md.CrossSection([contour_fond]).extrude(bas.PAROI).translate([0,0,fond])-bas.cyl(0,0,ouverture,fond-1,fond+bas.PAROI+1)
    toit=(ext-ouverture_mecanisme(c)).extrude(bas.PAROI).translate([0,0,bas.Z+h-bas.PAROI])
    pi=carte_pi(source).transform(matrice(poses[PI]))
    henge=equipement(source,HENGE).transform(matrice(poses[HENGE]))
    boitier=bas.normaliser(source,("henge",),"henge",np.zeros(3))["henge"].transform(matrice(poses[HENGE]))
    # Préserver au moins 2 mm de peau sur le profil d'origine sous la coupe.
    evidement=interne
    for z in np.linspace(fond,bas.Z,12):
        bord=max(coque.slice(z).to_polygons(),key=lambda p:np.ptp(p[:,0]))
        evidement=evidement^md.CrossSection([bord]).offset(-bas.PAROI)
    bas_coque=bas.tranche(coque,-2,bas.Z)-evidement.extrude(bas.Z-fond-bas.PAROI+.1).translate([0,0,fond+bas.PAROI])
    peau=bas_coque+bas.tranche(coque,bas.Z,240).translate([0,0,h])+parois
    if avec_fil:
        plan=lire(dest/"fil-propose.json")
        pts=np.array(plan["points_avec_extremites_mm"])
        # Usiner le couvercle à la traversée. La peau extérieure demeure entière.
        secteur=(pts[:,2]>bas.Z+h-bas.PAROI-8)&(pts[:,2]<bas.Z+h+8)
        i=np.flatnonzero(secteur)
        if len(i):
            toit=toit-fil.cordon(pts[max(0,i[0]-1):i[-1]+2],fil.RAYON+3.6)
    pieces={PI:pi,"henge":boitier,"henge_connectique":henge-boitier,bas.COQUE:peau,
            "plancher_etage":sol}
    if avec_fil:pieces.update(couvercle_etage=toit,fil_option_dht22=fil.cordon(pts,fil.RAYON))
    modele=ET.parse(REF/"robot.xml")
    for a in modele.findall("./asset/*[@file]"):
        a.set("file",Path(os.path.relpath(REF/a.get("file"),dest)).as_posix())
    torse=modele.find(".//body[@name='body_down_3dprint']")
    pos=np.fromstring(torse.get("pos"),sep=" ")
    pos[2]+=(h-9)/1000
    torse.set("pos"," ".join(map(str,pos)))
    data=bas.mj.MjData(c.m)
    bas.mj.mj_forward(c.m,data)
    corps=data.body("body_down_3dprint")
    inv=corps.xmat.reshape(3,3).T
    local=np.c_[inv,-inv@(corps.xpos*1000+[0,0,h-9])]
    for g in list(torse.findall("geom")):
        if g.get("name") in ANCIENS or g.get("mesh")=="body_down_3dprint":
            torse.remove(g)
    for n,o in pieces.items():
        mesh="logement_"+n.split("/")[-1]
        bas.exporter(dest/(mesh+".stl"),o.transform(local))
        ET.SubElement(modele.find("asset"),"mesh",name=mesh,file=mesh+".stl",scale=".001 .001 .001")
        ET.SubElement(torse,"geom",name=n,type="mesh",mesh=mesh,group="1",mass="0",contype="0",conaffinity="0")
    modele.write(dest/"robot.xml",encoding="utf-8")
    shutil.copyfile(REF/"scene.xml",dest/"scene.xml")
    if not avec_fil:
        shutil.copyfile(REF/"cycle-essai.npz",dest/"cycle-essai.npz")


def parcours_vertical():
    """Altitude inférieure du volume balayé, pour chercher sous toutes les bielles."""
    cache=OUT/"dessous.npy"
    if cache.exists():return np.load(cache)
    c=bas.charger(REF)
    niveau=np.full((161,161),190.)
    for g in c.geoms:
        if c.names[g] in ANCIENS or c.m.geom_bodyid[g]==c.m.body("body_foot_3dprint").id:
            continue
        pts=recherche.nuage(c.shapes[g])
        for rs,ts in c.phases.values():
            rs,ts=rs[:,g],ts[:,g]
            mobile=np.ptp(ts,axis=0).max()>.01 or np.ptp(rs,axis=0).max()>.0001
            for i in np.linspace(0,len(ts)-1,min(len(ts),65),dtype=int) if mobile else [0]:
                p=pts@rs[i].T+ts[i]
                p=p[p[:,2]<94]
                ij=np.rint(p[:,:2]+80).astype(int)
                ok=((ij>=0)&(ij<161)).all(axis=1)
                np.minimum.at(niveau,tuple(ij[ok].T),p[ok,2])
            if not mobile:break
    r=3.55
    dessous=niveau-r
    for dx in range(-4,5):
        for dy in range(-4,5):
            if dx*dx+dy*dy>r*r:continue
            dec=ndimage.shift(niveau,(dx,dy),order=0,cval=0)-np.sqrt(r*r-dx*dx-dy*dy)
            dessous=np.minimum(dessous,dec)
    np.save(cache,dessous)
    return dessous


def affiner_altitude():
    c=bas.charger(bas.SOURCE)
    dessous=parcours_vertical()
    _,rayon=section(c)
    objets=[carte_pi(c),equipement(c,HENGE)]
    clouds=[points_repartis(o,450) for o in objets]
    sommets=[np.array(o.to_mesh().vert_properties[:,:3])[ConvexHull(o.to_mesh().vert_properties[:,:2]).vertices] for o in objets]
    offres=[]
    origines=[lire(path) for path in sorted(OUT.glob("pi-axial-*/choix.json"))]
    if (OUT/"paires-planes.json").exists():
        origines.extend(p for _,p in lire(OUT/"paires-planes.json"))
    for choix in origines:
        poses=[choix[n] for n in (PI,HENGE)]
        for tour in range(0,360,20):
            rz=Rotation.from_euler("z",tour,degrees=True)
            base=[rz*Rotation.from_quat(p["q"]) for p in poses]
            ancrages=[rz.apply(p["t"]) for p in poses]
            def place(x,base=base,ancrages=ancrages):
                rot=[Rotation.from_euler("z",x[i+2],degrees=True)*r for i,r in zip((0,3),base)]
                t=[v+np.r_[x[i:i+2],0] for i,v in zip((0,3),ancrages)]
                return rot,t
            def cout(x,place=place,detail=False):
                rots,ts=place(x)
                hauteurs=[]
                for k,(rot,trans) in enumerate(zip(rots,ts)):
                    p=rot.apply(clouds[k])+trans
                    zlibre=ndimage.map_coordinates(dessous,(p[:,:2]+80).T,order=1,prefilter=False,cval=0)
                    diff=p[:,2]+9-zlibre
                    hauteurs.append(max(diff.max(),26.2))
                    sommet=rot.apply(sommets[k])+trans
                    mur=rayon-np.linalg.norm(sommet[:,:2],axis=1).max()
                    hauteurs.append(26.2+5*max(3.35-mur,0))
                local=rots[1].inv().apply(rots[0].apply(clouds[0])+ts[0]-ts[1])
                for half in ([32,19,9.5],[35,8,10],[47.8,7.8,2.8]):
                    delta=np.abs(local)-half
                    d=(np.linalg.norm(np.maximum(delta,0),axis=1)+np.minimum(delta.max(1),0)).min()
                    hauteurs.append(26.2+5*max(3.55-d,0))
                return hauteurs if detail else max(hauteurs)+.12*sum(hauteurs)
            x=np.zeros(6)
            offres.append((cout(x),cout,place))
    # Plusieurs orientations globales et les deux solutions de départ.
    offres.sort(key=lambda s:s[0])
    candidats=[]
    for _,cout,place in offres[:35]:
        res=optimize.minimize(cout,np.zeros(6),method="Powell",bounds=[(-13,13),(-13,13),(-22,22)]*2,
                              options=dict(maxiter=14,xtol=.05,ftol=.0002))
        rots,ts=place(res.x)
        poses=[dict(q=r.as_quat().tolist(),t=t.tolist()) for r,t in zip(rots,ts)]
        formes=[o.transform(matrice(p)) for p,o in zip(poses,objets)]
        lateral=min(rayon-np.linalg.norm(o.to_mesh().vert_properties[:,:2],axis=1).max() for o in formes)
        if min(lateral,formes[0].min_gap(formes[1],5))<3.05:continue
        h=max(cout(res.x,detail=True)[::2][:2])
        candidats.append((round(float(h),3),dict(zip([PI,HENGE],poses))))
    candidats.sort(key=lambda t:t[0])
    fils.enregistrer(OUT/"classement-altitudes.json",candidats)
    if candidats:
        hauteur=max(26.3,np.ceil(candidats[0][0]*10)/10)
        dest=nom_etage(hauteur)
        dest.mkdir(exist_ok=True)
        fils.enregistrer(dest/"choix-vertical.json",candidats[0][1])
        if not (dest/"choix.json").exists():shutil.copyfile(dest/"choix-vertical.json",dest/"choix.json")
        print("Altitude présélectionnée",hauteur,flush=True)


def controler(h):
    dest=nom_etage(h)
    construire(h,True)
    poses,repos,bilan=[],[],{}
    bas.verifier(poses,True,str((dest/"scene.xml").resolve()),bilan,repos,pose_video=True)
    i,j=bilan["debut_descente"],bilan["debut_reveil"]
    np.savez(dest/"cycle-essai.npz",descente=poses[i:j],repos=repos,reveil=poses[j:])
    c=bas.charger(dest)
    objets={PI:bas.fixe(c,PI),HENGE:bas.union(bas.fixe(c,n) for n in bas.HENGE),
            "plancher_etage":bas.fixe(c,"plancher_etage"),"couvercle_etage":bas.fixe(c,"couvercle_etage")}
    controles={}
    for n,o in objets.items():
        exclus={n,fil.FIL}
        if n==HENGE:exclus.update(bas.HENGE)
        if n.endswith("_etage"):exclus.update([bas.COQUE]) # liaison imprimée voulue
        ids=[g for g in c.geoms if c.names[g] not in exclus]
        controles[n]=c.measure(o,ids,3.8)
        print(n,{ph:sorted((v["min_borne_mm"],k) for k,v in m.items())[:5] for ph,m in controles[n].items()},flush=True)
    ext,_=section(bas.charger(bas.SOURCE))
    paroi=virole(bas.charger(REF),h,ext)
    exclus={bas.COQUE,bas.etude.ref.COQUE,"plancher_etage","couvercle_etage"}
    controles["paroi_ajoutee"]=c.measure(paroi,[g for g in c.geoms if c.names[g] not in exclus],3.8)
    fils.enregistrer(dest/"mecanique.json",dict(cycle=bilan,jeux=controles))
    mesures=fil.controler(dest,lire(dest/"fil-propose.json"),True,True,fil.bornes(dest,h))
    fils.enregistrer(dest/"jeux-fil.json",mesures)
    print("fil",{ph:min((v["min_borne_mm"],k) for k,v in mesures[ph].items()) for ph in neuf.PHASES},flush=True)


def seuil_solides():
    c=bas.charger(REF)
    source=bas.charger(bas.SOURCE)
    candidats=lire(OUT/"classement-altitudes.json")
    if (OUT/"paires-planes.json").exists():candidats+=lire(OUT/"paires-planes.json")
    for path in OUT.glob("pi-axial-*/choix.json"):
        candidats.append((0,lire(path)))
    exclure=ANCIENS|{fil.FIL}
    torse=[g for g in c.geoms if c.names[g] not in exclure and c.m.geom_bodyid[g]!=c.m.body("body_foot_3dprint").id]
    pi=carte_pi(source)
    he=equipement(source,HENGE)
    solutions=[]
    for _,poses in candidats:
        objets=[o.transform(matrice(poses[n])) for o,n in [(pi,PI),(he,HENGE)]]
        if objets[0].min_gap(objets[1],3.1)<3.05:continue
        def passe(h):
            for o in objets:
                objet=o.translate([0,0,9-h])
                for g in torse:
                    resultat=c.measure(objet,[g],3.035)
                    if any(m and min(v["min_borne_mm"] for v in m.values())<3 for m in resultat.values()):
                        return False
            return True
        lo,hi=261,400 if not solutions else min(s[0] for s in solutions)
        if not passe(hi/10):continue
        while hi-lo>1:
            milieu=(hi+lo)//2
            if passe(milieu/10):hi=milieu
            else:lo=milieu
        solutions.append((hi,poses))
        solutions.sort(key=lambda t:t[0])
        fils.enregistrer(OUT/"seuils-solides.json",solutions)
        print("Essai sur trajectoires complètes :",hi/10,flush=True)
    if not solutions:raise ValueError("Aucune solution sur les solides à +40 mm")
    k,poses=solutions[0]
    # Garder l'enveloppe verticale des cartes sous le couvercle, tolérance du balayage comprise.
    h=max(k/10,26.3)
    dest=nom_etage(h)
    dest.mkdir(exist_ok=True)
    fils.enregistrer(dest/"choix-qualifie.json",poses)
    fils.enregistrer(dest/"choix.json",poses)
    print("Candidat final",h,flush=True)


def explorer_plan():
    """Chercher les positions des deux cartes indépendamment dans le disque."""
    c=bas.charger(bas.SOURCE)
    objets=[carte_pi(c),equipement(c,HENGE)]
    _,rayon=section(c)
    champ=parcours_vertical()
    options=[]
    for k,obj in enumerate(objets):
        offres=[]
        centre=np.mean(np.reshape(obj.bounding_box(),(2,3)),axis=0)
        p=points_repartis(obj,250)-centre
        verts=np.array(obj.to_mesh().vert_properties[:,:3])
        bord=verts[ConvexHull(verts[:,:2]).vertices]-centre
        grille=np.mgrid[-55:56:2,-55:56:2].reshape(2,-1).T
        for envers in (0,180) if not k else (0,):
            for angle in range(0,360,3):
                rot=Rotation.from_euler("ZY",[angle,envers],degrees=True)
                edge=rot.apply(bord)
                xy=grille[(np.sum((grille[:,None]+edge[None,:,:2])**2,axis=2).max(1)<(rayon-3.1)**2)]
                z=PLANCHER+3.035-rot.apply(verts-centre)[:,2].min()
                requis=np.full(len(xy),26.2)
                for pt in rot.apply(p):
                    ij=xy+np.rint(pt[:2]+80).astype(int)
                    requis=np.maximum(requis,z+pt[2]+9-champ[tuple(ij.T)])
                for idx in np.flatnonzero(requis<=34):
                    t=np.r_[xy[idx],z]-rot.apply(centre)
                    offres.append((requis[idx],dict(q=rot.as_quat().tolist(),t=t.tolist())))
        options.append(sorted(offres,key=lambda e:e[0]))
    print("Poses sous le mécanisme avant appariement",[len(o) for o in options],flush=True)
    hr=Rotation.from_quat([p["q"] for _,p in options[1]]).as_matrix()[:,:2,:2]
    ht=np.array([p["t"][:2] for _,p in options[1]])
    hs=np.array([s for s,p in options[1]])
    best=34.
    gagnants=[]
    formes={}
    nc=0
    for s,pa in options[0]:
        if s>best:break
        rot=Rotation.from_quat(pa["q"]).as_matrix()[:2,:2]
        t=np.array(pa["t"][:2])
        ids=np.flatnonzero(hs<=best)
        # Éliminer les intersections horizontales certaines des boîtes pleines.
        for lo,hi in (([-75.5,-28],[9.5,28]),([-11,-27],[11,27]),([10.5,-9],[25.5,27]),([-72,-38],[-58,-26])):
            a,b=np.array(lo),np.array(hi)
            ctr=rot@((a+b)/2)+t
            half=(b-a)/2
            v=ht[ids]-ctr
            axes=hr[ids]
            prod=np.abs(axes.transpose(0,2,1)@rot)
            d1=np.abs(v@rot)-half-np.array([32,19])@prod
            d2=np.abs(np.einsum("ni,nij->nj",v,axes))-[32,19]-np.einsum("nij,j->ni",prod,half)
            ids=ids[(d1.max(1)>0)|(d2.max(1)>0)]
            if not len(ids):break
        if not len(ids):continue
        o=objets[0].transform(matrice(pa))
        for i in ids:
            if max(s,hs[i])>best:break
            if i not in formes:formes[i]=objets[1].transform(matrice(options[1][i][1]))
            if o.min_gap(formes[i],3.1)<3.05:continue
            score=float(max(s,hs[i]))
            if not gagnants or score<best-.02:
                gagnants.append((score,{PI:pa,HENGE:options[1][i][1]}))
                best=score
            nc+=1
            break
        if best<=26.2 and nc>=1:break
    print("Paires retenues",len(gagnants),"seuil indicatif",best,flush=True)
    fils.enregistrer(OUT/"paires-planes.json",sorted(gagnants,key=lambda v:v[0])[:12])


def minimiser(indice=None,incliner=False):
    """Affiner hauteur, translations et lacets avec les distances aux maillages."""
    src=bas.charger(bas.SOURCE)
    c=bas.charger(REF)
    _,rayon=section(src)
    osol=[carte_pi(src),equipement(src,HENGE)]
    obs=[g for g in c.geoms if c.names[g] not in ANCIENS and c.m.geom_bodyid[g]!=c.m.body("body_foot_3dprint").id]
    h0,poses=lire(OUT/"seuils-solides.json")[0]
    if indice is not None:
        _,poses=lire(OUT/"paires-planes.json")[indice]
        h0=355
    if incliner:
        candidats=[lire(p) for p in OUT.glob("minimum-affine*.json")]
        choix=sorted(candidats,key=lambda p:p["h"])[indice or 0]
        h0=10*choix["h"]
        poses=choix["poses"]
    h=h0/10
    formes=[o.transform(matrice(poses[n])) for o,n in zip(osol,(PI,HENGE))]
    meilleur=(float("inf"),None)
    for iteration in range(24):
        haut=[o.translate([0,0,9-h]) for o in formes]
        actifs=[]
        for k,o in enumerate(haut):
            bilan=c.measure(o,obs,5.5)
            for g in obs:
                vus=[]
                for ph,mes in bilan.items():
                    v=mes.get(c.names[g])
                    if not v:continue
                    i=v["pose"]
                    r,t=c.phases[ph]
                    m=np.c_[r[i,g],t[i,g]]
                    if any(np.linalg.norm(m-old)<.09 for old in vus):continue
                    vus.append(m)
                    actifs.append((k,c.shapes[g].transform(m)))
        pivots=[.5*(np.array(o.bounding_box()[:3])+o.bounding_box()[3:]) for o in formes]
        def transformer(x):
            mats=[]
            for k,ctr in enumerate(pivots):
                if incliner:
                    rot=Rotation.from_rotvec(np.radians(x[6*k+3:6*k+6])).as_matrix()
                    delta=x[6*k:6*k+3]
                else:
                    rot=Rotation.from_euler("z",x[3*k+2],degrees=True).as_matrix()
                    delta=np.r_[x[3*k:3*k+2],0]
                mats.append(np.c_[rot,ctr+delta-rot@ctr])
            return mats
        def marges(x):
            mats=transformer(x)
            pieces=[o.transform(m) for o,m in zip(formes,mats)]
            mobiles=[o.translate([0,0,9-h-x[-1]]) for o in pieces]
            vec=[mobiles[k].min_gap(obstacle,8.) for k,obstacle in actifs]
            vec.append(pieces[0].min_gap(pieces[1],8.))
            for o in pieces:
                vec.append(rayon-float(np.linalg.norm(o.to_mesh().vert_properties[:,:2],axis=1).max()))
                if incliner:
                    box=o.bounding_box()
                    vec.extend([box[2]-PLANCHER,bas.Z+h+x[-1]-bas.PAROI-box[5]])
            return np.array(vec)
        zero=np.zeros(13 if incliner else 7)
        gaps=marges(zero)
        if gaps.min()>=3.031 and h<meilleur[0]:
            meilleur=(h,poses)
        print("affinage",iteration,round(h,3),round(gaps.min(),3),flush=True)
        if h<=26.301 and gaps.min()>=3.04:break
        pas=np.full(len(zero),.035 if incliner else .08)
        jac=np.column_stack([(marges(v)-marges(-v))/(2*eps) for v,eps in zip(np.diag(pas),pas)])
        groupe=[(-1.5,1.5),(-1.5,1.5),(-2,2)]
        if incliner:groupe=[(-1.5,1.5)]*2+[(-.6,.6)]+[(-1,1)]*2+[(-2,2)]
        limites=groupe*2+[(max(-1.5,26.3-h),2)]
        res=optimize.linprog([0]*(len(zero)-1)+[1],A_ub=-jac,b_ub=gaps-3.045,bounds=limites,method="highs")
        if not res.success:break
        x=res.x
        for scale in (1.,.6,.3,.15,.06):
            delta=x*scale
            nouvelles=marges(delta)
            if nouvelles.min()>=min(3.035,gaps.min()+.001):
                break
        else:break
        if np.linalg.norm(delta)<.002:break
        cartes=transformer(delta)
        for k,n in enumerate((PI,HENGE)):
            m=cartes[k]@np.vstack([matrice(poses[n]),[0,0,0,1]])
            poses={**poses,n:dict(q=Rotation.from_matrix(m[:,:3]).as_quat().tolist(),t=m[:,3].tolist())}
        formes=[o.transform(matrice(poses[n])) for o,n in zip(osol,(PI,HENGE))]
        h+=delta[-1]
    h,p=meilleur
    if p is None:return
    h=float(np.ceil(h*10-1e-8)/10)
    dest=nom_etage(h)
    dest.mkdir(exist_ok=True)
    fichier="minimum-affine.json" if indice is None else f"minimum-affine-{indice}.json"
    if incliner:fichier=f"minimum-incline-{indice}.json"
    fils.enregistrer(OUT/fichier,dict(h=h,poses=p))
    if not (dest/"choix.json").exists():fils.enregistrer(dest/"choix.json",p)
    print("minimum affiné",h,flush=True)


def seuil_pose(h):
    dest=nom_etage(h)
    poses=lire(dest/"choix.json")
    c=bas.charger(REF)
    src=bas.charger(bas.SOURCE)
    objets={PI:carte_pi(src).transform(matrice(poses[PI])),HENGE:equipement(src,HENGE).transform(matrice(poses[HENGE]))}
    ids=[g for g in c.geoms if c.names[g] not in ANCIENS and c.m.geom_bodyid[g]!=c.m.body("body_foot_3dprint").id]
    temoins={}
    z=h
    while z>=26.2-1e-8:
        mesures={}
        for n,o in objets.items():
            obs=c.measure(o.translate([0,0,9-z]),ids,4.35)
            mesures[n]={phase:min(((v["min_borne_mm"],k,v["min_observe_mm"]) for k,v in m.items()),default=(4.32,"seuil de recherche",None)) for phase,m in obs.items()}
        temoins[f"{z:.1f}"]=mesures
        if min(v[0] for m in mesures.values() for v in m.values())<3:break
        z=round(z-.1,1)
    fils.enregistrer(dest/"hauteur-voisine.json",temoins)
    print(temoins,flush=True)


def etagere_basse(hauteurs):
    """Descendre ensemble la baie et le mécanisme jusqu'à la limite du pied fixe."""
    src=bas.charger(bas.SOURCE)
    c=bas.charger(REF)
    pied=[g for g in c.geoms if c.m.geom_bodyid[g]==c.m.body("body_foot_3dprint").id]
    retenues=[]
    for initiale in hauteurs:
        initial=nom_etage(initiale)
        p=lire(initial/"choix.json")
        route=lire(initial/"fil-propose.json")
        pts=np.array(route["points_avec_extremites_mm"])
        formes={PI:carte_pi(src).transform(matrice(p[PI])),HENGE:equipement(src,HENGE).transform(matrice(p[HENGE])),fil.FIL:fil.cordon(pts,fil.RAYON)}
        def bilan(d):
            # La tablette repose sur la périphérie du corps tournant et laisse
            # un passage Ø110 au plateau Ø103 et au roulement du pied.
            z=bas.FOND-d
            coque=bas.fixe(src,bas.COQUE)
            bord=max(coque.slice(z).to_polygons(),key=lambda poly:np.ptp(poly[:,0]))
            tablette=md.CrossSection([bord]).extrude(bas.PAROI).translate([0,0,z])-bas.cyl(0,0,55,z-1,z+4)
            resultat={}
            for n,o in {**{k:v.translate([0,0,-d]) for k,v in formes.items()},"tablette":tablette}.items():
                m=c.measure(o,pied,4.35)
                resultat[n]=min(((v["min_borne_mm"],nom,ph,v["min_observe_mm"]) for ph,l in m.items() for nom,v in l.items()),default=(4.32,"seuil","cycle",None))
            return resultat
        essais={}
        lo,hi=0,120
        while hi-lo>1:
            i=(hi+lo)//2
            jeu=bilan(i/10)
            essais[str(i)]=jeu
            if min(v[0] for v in jeu.values())>=3:lo=i
            else:hi=i
        d=lo/10
        h=round(initiale-d,1)
        retenues.append((h,d,initiale,essais))
        print("tablette",initiale,"=>",h,"facteur limitant",essais.get(str(hi)),flush=True)
    for h,d,initiale,essais in retenues:
        if d==0:continue
        initial=nom_etage(initiale)
        dest=nom_etage(h)
        dest.mkdir(exist_ok=True)
        poses=lire(initial/"choix.json")
        for p in poses.values():p["t"][2]-=d
        plan=lire(initial/"fil-propose.json")
        plan["points_avec_extremites_mm"]=(np.array(plan["points_avec_extremites_mm"])-[0,0,d]).tolist()
        plan["repere"]=f"Monde au neutre, rehausse totale +{h:g} mm"
        fils.enregistrer(dest/"choix.json",poses)
        fils.enregistrer(dest/"fil-propose.json",plan)
        fils.enregistrer(dest/"plancher.json",dict(descente_mm=d,rayon_ouverture_mm=55,reference_mm=initiale,controles_pied=essais))
    print("minimum avec tablette",min(s[0] for s in retenues),flush=True)


if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    if sys.argv[1]=="chercher":
        chercher(list(map(float,sys.argv[2:])))
    elif sys.argv[1]=="ajuster":
        ajuster(list(map(float,sys.argv[2:])))
    elif sys.argv[1]=="vertical":
        affiner_altitude()
    elif sys.argv[1]=="seuil":
        seuil_solides()
    elif sys.argv[1]=="plan":
        explorer_plan()
    elif sys.argv[1]=="minimiser":
        minimiser(int(sys.argv[2]) if len(sys.argv)>2 else None)
    elif sys.argv[1]=="incliner":
        minimiser(int(sys.argv[2]),True)
    elif sys.argv[1]=="voisin":
        seuil_pose(float(sys.argv[2]))
    elif sys.argv[1]=="tablette":
        etagere_basse(list(map(float,sys.argv[2:])))
    elif sys.argv[1]=="fil":
        h=float(sys.argv[2])
        dest=nom_etage(h)
        construire(h,False)
        fil.calculer_champ(dest,h)
        fil.passage(dest,h)
        fil.affiner(dest,h)
    elif sys.argv[1]=="cycle":
        controler(float(sys.argv[2]))
