"""Dimensionnement en mm d'un étage tournant pour le Pi 4 et le Henge."""
import json
import os
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import manifold3d as md
import numpy as np
from scipy.spatial.transform import Rotation
from scipy import ndimage, optimize

import reimplantation_servo as etude
from profil_s1 import charger, fixe, geom
from cao import M, boite, cyl, tube, union, exporter
from verifier import mj, verifier

SOURCE=etude.OUT/"centre"
OUT=etude.OUT.parent/"compartiment-bas"
Z=43.5
FOND=39.7
PAROI=2.
PI=("pi4_ports","pi4_fiches","pi4_pcb","pi4_usbc","pi4_gpio","pi4_composants")
HENGE=("henge","henge_connectique")
COQUE="body_down_3dprint/body_down_3dprint"
SUPPORTS=("platine_henge_servo","contreplaque_henge_servo")


def json_out(nom,obj):
    (OUT/nom).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+"\n","utf8")


def enveloppe(points,r):
    return union([*(M.sphere(r,32).translate(a) for a in points),
                  *(tube(a,b,r) for a,b in zip(points,points[1:]) if np.linalg.norm(np.subtract(a,b))>.001)])


def arrondir(points,rayon):
    """Raccords circulaires tangents. Refuser les segments trop courts."""
    p=np.asarray(points,float)
    coins=[]
    for a,b,c in zip(p,p[1:],p[2:]):
        u=b-a; v=c-b
        u/=np.linalg.norm(u); v/=np.linalg.norm(v)
        theta=np.arccos(np.clip(u@v,-1,1))
        if theta<1e-6:
            coins.append((b,b,[b]))
            continue
        d=rayon*np.tan(theta/2)
        debut=b-u*d
        normal=(v-u*(u@v))/np.sin(theta)
        centre=debut+rayon*normal
        arc=[centre+rayon*(np.sin(t)*u-np.cos(t)*normal) for t in np.linspace(0,theta,1+int(np.ceil(theta/.13)))]
        coins.append((debut,arc[-1],arc))
    for i,(a,b) in enumerate(zip(p,p[1:])):
        prev=p[0] if not i else coins[i-1][1]
        suiv=p[-1] if i==len(p)-2 else coins[i][0]
        if (suiv-prev)@(b-a)<-.01: raise ValueError(f"Rayon {rayon} trop grand pour {a}, {b}")
    return np.array([p[0],*(v for _,_,arc in coins for v in arc),p[-1]])


def normaliser(c,noms,ancre,centre):
    g=geom(c,ancre)
    rs,ts=c.phases["repos"]
    inv=rs[0,g].T
    trans=np.c_[inv,centre-inv@ts[0,g]]
    return {n:fixe(c,n).transform(trans) for n in noms}


def implantation(c,h,pose=(0,0,0)):
    z=FOND+15
    sortie_haute=Z+h-z+2
    electronique=normaliser(c,PI,"pi4_ports",np.array([24.,20.,z]))
    electronique.update(normaliser(c,HENGE,"henge",np.array([0.,-40.5,z])))
    # Les extrémités verticales constituent les interfaces de raccordement
    # aux faisceaux existants. Alimentation Pi reliée de bout en bout.
    p=lambda x,y,d=0:(x,y,z+d)
    routes={
        "Q1_entree_Henge":(2.5,9,[p(35,-40.5),p(46,-40.5),p(46,-40.5,sortie_haute)]),
        "Henge_F2":(2.8,8,[p(-35,-45.5),p(-45,-45.5),p(-45,-45.5,-17)]),
        "Henge_Pi_5V":(2.4,5.5,[p(-35,-35.5),p(-53,-35.5),p(-53,-23.5),p(-41,-23.5),p(-41,-18)]),
        "USB_Servo":(1.7,8,[p(49.5,23),p(58,23),p(58,23,sortie_haute)]),
        "USB_camera":(1.7,8,[p(49.5,14),p(61,14),p(61,14,sortie_haute)]),
        "USB_Flex":(2.,8,[p(49.5,31),p(57.8,31),p(57.8,31,sortie_haute)]),
        "GPIO":(2.4,7,[p(0,47),p(0,59),p(0,59,sortie_haute)]),
    }
    dx,dy,angle=pose
    rot=Rotation.from_euler("z",angle,degrees=True).as_matrix()
    trans=np.c_[rot,[dx,dy,0]]
    return {k:o.transform(trans) for k,o in electronique.items()},{k:(r,arrondir(points,bend)@rot.T+[dx,dy,0]) for k,(r,bend,points) in routes.items()}


def tranche(shape,a,b):
    return shape^boite([-180,-180,a],[180,180,b])


def chercher(c):
    pas=2.
    origine=np.array([-80,-80,-4])
    occ=np.zeros((82,82,60),bool)
    for g in c.geoms:
        n=c.names[g]
        if n in (*PI,*HENGE,*SUPPORTS,COQUE) or c.m.geom_bodyid[g]==c.m.body("body_foot_3dprint").id:
            continue
        o=c.shapes[g]
        pts=etude.ref.base.precedent.nuage(o,1.3)
        if '3dprint' not in n: pts=np.vstack([pts,etude.ref.base.precedent.interieur(o)])
        for rs,ts in c.phases.values():
            mobile=np.ptp(ts[:,g],0).max()>.01 or np.ptp(rs[:,g],0).max()>.0001
            for i in np.linspace(0,len(ts)-1,45,dtype=int) if mobile else [0]:
                idx=np.rint((pts@rs[i,g].T+ts[i,g]-origine)/pas).astype(int)
                idx=idx[((idx>=0)&(idx<occ.shape)).all(1)]
                occ[tuple(idx.T)]=1
            if not mobile: break
    champ=pas*(ndimage.distance_transform_edt(~occ)-ndimage.distance_transform_edt(occ))
    eq,_=implantation(c,30)
    points=[etude.ref.base.mono.occ_points(o) for o in eq.values()]
    lignes=[]
    for h in (27,28,29,30,31,32,33,34,35,36):
        _,routes=implantation(c,h)
        fils=[etude.ref.base.precedent.nuage(enveloppe(p,r),1.2) for r,p in routes.values()]
        pts=etude.compacter(np.vstack(points+fils),2.)
        offres=[]
        for angle in range(0,360,4):
            rot=Rotation.from_euler("z",angle,degrees=True).as_matrix()
            xyz=pts@rot.T
            for x in (-5,0,5):
                for y in (-5,0,5):
                    coord=xyz+[x,y,0]
                    mur=72.6-np.linalg.norm(coord[:,:2],axis=1).max()
                    d=ndimage.map_coordinates(champ,((coord-[0,0,h]-origine)/pas).T,order=1,mode="constant",cval=-4)
                    offres.append([round(float(min(mur,d.min())),3),x,y,angle])
        def noter(pose):
            x,y,a=pose
            coord=pts@Rotation.from_euler("z",a,degrees=True).as_matrix().T+[x,y,0]
            d=ndimage.map_coordinates(champ,((coord-[0,0,h]-origine)/pas).T,order=1,mode="constant",cval=-4)
            marges=np.minimum(d,73.0-np.linalg.norm(coord[:,:2],axis=1))
            return -marges.min()+.16*np.maximum(4.5-marges,0).max()+.02*np.maximum(5-marges,0).mean()
        finales=[]
        for _,x,y,a in sorted(offres,reverse=True):
            if any(abs((a-v[3]+180)%360-180)<12 for v in finales): continue
            res=optimize.minimize(noter,[x,y,a],method="Powell",bounds=[(-9,9),(-9,9),(a-12,a+12)],
                                  options=dict(maxiter=14,xtol=.035,ftol=.001))
            finales.append([-res.fun,*res.x])
            if len(finales)>=8: break
        lignes.append([h,sorted(finales,reverse=True)])
    json_out("recherche.json",lignes)
    print(lignes,flush=True)


def selection(c):
    propositions=json.loads((OUT/"recherche.json").read_bytes())
    tem={}
    for g in c.geoms:
        n=c.names[g]
        if n in (*PI,*HENGE,*SUPPORTS,COQUE) or c.m.geom_bodyid[g]==c.m.body("body_foot_3dprint").id: continue
        tem[g]=[]
        for rs,ts in c.phases.values():
            mobile=np.ptp(ts[:,g],0).max()>.01 or np.ptp(rs[:,g],0).max()>.0001
            for i in np.linspace(0,len(ts)-1,13,dtype=int) if mobile else [0]:
                s=c.shapes[g].transform(np.c_[rs[i,g],ts[i,g]])
                if s.bounding_box()[2]<61: tem[g].append((s,np.array(s.bounding_box())))
            if not mobile: break
    choix=[]
    for h,candidats in propositions:
        eq,fils=implantation(c,h)
        obj=union([*eq.values(),*(enveloppe(p,r) for r,p in fils.values())])
        xy=obj.to_mesh().vert_properties[:,:2]
        bilan=[]
        for _,dx,dy,a in candidats:
            rot=Rotation.from_euler("z",a,degrees=True).as_matrix()
            point=xy@rot[:2,:2].T+[dx,dy]
            lateral=73.0-np.linalg.norm(point,axis=1).max()
            o=obj.transform(np.c_[rot,[dx,dy,-h]])
            b=np.array(o.bounding_box())
            jeux={}
            for g,sequence in tem.items():
                for s,bb in sequence:
                    if np.any(np.maximum(b[:3]-bb[3:],bb[:3]-b[3:])>3.7): continue
                    gap=o.min_gap(s,3.7)
                    if gap<3.7: jeux[c.names[g]]=min(jeux.get(c.names[g],3.7),gap)
            mini=min(float(lateral),min(jeux.values(),default=3.7))
            bilan.append([mini,dx,dy,a,jeux])
        bilan.sort(reverse=True,key=lambda v:v[0])
        choix.append([h,bilan])
        json_out("selection.json",choix)
        if bilan[0][0]>=3.05:
            complete=c.measure(obj.transform(np.c_[Rotation.from_euler("z",bilan[0][3],degrees=True).as_matrix(),
                                           [bilan[0][1],bilan[0][2],-h]]),list(tem),3.08)
            if all(all(v["min_borne_mm"]>=3. for v in m.values()) for m in complete.values()):
                json_out("implantation.json",dict(h=h,pose=bilan[0][1:4],controle=complete))
                print("Position dégagée",h,bilan[0],flush=True)
                return


def passages_mecanisme(c):
    """Projection des solides proches du couvercle, dans le repère avant rehausse."""
    grille=np.zeros((161,161),bool)
    for g in c.geoms:
        nom=c.names[g]
        if nom in (*PI,*HENGE,*SUPPORTS,COQUE) or c.m.geom_bodyid[g]==c.m.body("body_foot_3dprint").id:
            continue
        forme=c.shapes[g]
        coins=np.array([[x,y,z] for x in forme.bounding_box()[::3] for y in forme.bounding_box()[1::3]
                        for z in forme.bounding_box()[2::3]])
        nuage=None
        for rs,ts in c.phases.values():
            rs=rs[:,g];ts=ts[:,g]
            limites=coins@rs.transpose(0,2,1)+ts[:,None]
            mobile=np.ptp(limites,0).max()>.02
            precedent=None
            for i in np.flatnonzero((limites[:,:,2].min(1)<Z+5)&(limites[:,:,2].max(1)>Z-PAROI-5)):
                if precedent is not None and np.max(np.linalg.norm(precedent-limites[i],axis=1))<.8: continue
                precedent=limites[i]
                if nuage is None:
                    nuage=etude.ref.base.precedent.nuage(forme,1)
                    if "3dprint" not in nom: nuage=np.vstack([nuage,etude.ref.base.precedent.interieur(forme)])
                p=nuage@rs[i].T+ts[i]
                p=p[(p[:,2]>Z-PAROI-5)&(p[:,2]<Z+5)]
                ij=np.rint(p[:,:2]+80).astype(int)
                ij=ij[((ij>=0)&(ij<161)).all(1)]
                grille[tuple(ij.T)]=1
                if not mobile: break
            if not mobile: break
    mask=ndimage.distance_transform_edt(~grille)<5.2
    rectangles=[]
    for x,row in enumerate(mask):
        bounds=np.flatnonzero(np.diff(np.r_[False,row,False]))
        for a,b in bounds.reshape(-1,2):
            rectangles.append(md.CrossSection.square([1,b-a]).translate((x-80.5,a-80.5)))
    return md.CrossSection.batch_boolean(rectangles,md.OpType.Add)


def construire(c,h,pose):
    composants,routes=implantation(c,h,pose)
    fils={k:enveloppe(p,r) for k,(r,p) in routes.items()}
    coque=fixe(c,COQUE)
    section=coque.slice(Z)
    contours=section.to_polygons()
    contour=max(contours,key=lambda a:abs(a[:,0]@np.roll(a[:,1],-1)-a[:,1]@np.roll(a[:,0],-1)))
    ext=md.CrossSection([contour])
    interieur=ext.offset(-PAROI)
    parois=(ext-interieur).extrude(h).translate((0,0,Z))
    contour_fond=max(coque.slice(FOND).to_polygons(),key=lambda a:abs(a[:,0]@np.roll(a[:,1],-1)-a[:,1]@np.roll(a[:,0],-1)))
    bas=md.CrossSection([contour_fond]).extrude(PAROI).translate((0,0,FOND))-cyl(0,0,14,FOND-1,FOND+PAROI+1)
    haut=(ext-passages_mecanisme(c)).extrude(PAROI).translate((0,0,Z+h-PAROI))
    passage=union(enveloppe(p,r+3.35) for r,p in routes.values())
    # Dégagements locaux pour les matériels qui dépassent sous le pont supérieur.
    bas=bas-passage
    haut=haut-passage
    avant=tranche(coque,-2,Z)+tranche(coque,Z,240).translate((0,0,h))
    # Fraiser localement les anciennes nervures aux sorties, tout en préservant
    # la peau extérieure par une limite radiale dans cette tranche du corps.
    reserva_cartes=union(s.hull().minkowski_sum(M.sphere(3.38,24)) for s in composants.values())
    fraisage=(passage+reserva_cartes)^cyl(0,0,71.8,Z-12,Z+h+12)
    corps=union([avant-fraisage,parois,bas,haut])
    # Reprendre les accessoires imprimés antérieurs qui occupaient le logement.
    # Conserver la portion basse sous l'étage, réserver les deux cartes et les fils.
    outil=union([reserva_cartes,passage,*(s.hull().minkowski_sum(M.sphere(3.38,24))
                           for n in etude.ref.CARTE for s in fixe(c,n).translate((0,0,h)).decompose() if s.volume()>.01)])
    supports={}
    for n in SUPPORTS:
        old=fixe(c,n)
        supports[n]=union([tranche(old,-1,Z),tranche(old,Z,170).translate((0,0,h))])-outil
    return composants,fils,routes,corps,supports,(bas,haut,parois)


def analyser(c,h,construction):
    eq,fils,routes,corps,appuis,etage=construction
    pi=union(eq[n] for n in PI); henge=union(eq[n] for n in HENGE)
    ensemble=pi+henge+union(fils.values())
    mesures={}
    def essai(a,b,s,t):
        mesures[a+" / "+b]=round(s.min_gap(t,15),4)
    essai("Pi équipé","Henge équipé",pi,henge)
    for n,s in {"Pi équipé":pi,"Henge équipé":henge,**fils}.items():
        for k,o in zip(("plancher","couvercle","flanc"),etage): essai(n,k,s,o)
        essai(n,"corps complet",s,corps)
        for k,o in appuis.items(): essai(n,k,s,o)
    for i,(a,fa) in enumerate(fils.items()):
        if a not in ("Q1_entree_Henge","Henge_F2","Henge_Pi_5V"): essai(a,"Henge",fa,henge)
        if a in ("Q1_entree_Henge","Henge_F2"): essai(a,"Pi",fa,pi)
        for b,fb in list(fils.items())[i+1:]: essai(a,b,fa,fb)
    for n in c.names.values():
        if n in (*PI,*HENGE,*SUPPORTS,COQUE): continue
        g=geom(c,n)
        if c.m.geom_bodyid[g]==c.m.body("body_foot_3dprint").id:
            # Un rayon cylindrique englobant le roulement et le plateau
            # couvre également le lacet entre les poses testées.
            if n=="bearing_6012zz" or n.endswith("body_turning_3dprint"):
                o=fixe(c,n); verts=o.to_mesh().vert_properties[:,:3]
                rayon=np.linalg.norm(verts[:,:2],axis=1).max()+.02
                o=cyl(0,0,rayon,verts[:,2].min(),verts[:,2].max())
                essai("équipement et fils",n,ensemble,o)
            else: essai("équipement et fils",n,ensemble,fixe(c,n))
        elif c.m.geom_bodyid[g]==c.m.body("body_down_3dprint").id:
            essai("équipement et fils",n,ensemble,fixe(c,n).translate([0,0,h]))
    return mesures


def rejouer(c,h,construction):
    eq,fils,routes,corps,appuis,etage=construction
    dest=OUT/f"modele-{h:g}"
    dest.mkdir(exist_ok=True)
    xml=ET.parse(SOURCE/"robot.xml")
    for asset in xml.findall("./asset/*[@file]"):
        asset.set("file",Path(os.path.relpath(SOURCE/asset.get("file"),dest)).as_posix())
    torse=xml.find(".//body[@name='body_down_3dprint']")
    pos=np.fromstring(torse.get("pos"),sep=" ")
    deplacement=np.array([0,0,h])
    torse.set("pos"," ".join(map(str,pos+deplacement/1000)))
    data=mj.MjData(c.m)
    mj.mj_forward(c.m,data)
    original=data.body("body_down_3dprint")
    inv=original.xmat.reshape(3,3).T
    local=np.c_[inv,-inv@(original.xpos*1000+deplacement)]
    for n,obj in {**eq,**fils,**appuis,"corps_etage":corps}.items():
        if n=="corps_etage":
            g=torse.find("geom[@mesh='body_down_3dprint']")
        else:
            g=torse.find("geom[@name='"+n+"']")
        if g is None:
            g=ET.SubElement(torse,"geom",name=n,group="1",mass="0",contype="0",conaffinity="0")
        for attr in ("pos","quat","size"): g.attrib.pop(attr,None)
        g.set("type","mesh")
        name="etage_"+n
        g.set("mesh",name)
        ET.SubElement(xml.find("asset"),"mesh",name=name,file=name+".stl",scale=".001 .001 .001")
        exporter(dest/(name+".stl"),obj.transform(local))
    xml.write(dest/"robot.xml",encoding="utf-8")
    shutil.copyfile(SOURCE/"scene.xml",dest/"scene.xml")
    poses,rest,bilan=[],[],{}
    verifier(poses,True,str((dest/"scene.xml").resolve()),bilan,rest,pose_video=True)
    i,j=bilan["debut_descente"],bilan["debut_reveil"]
    np.savez(dest/"cycle-essai.npz",descente=poses[i:j],repos=rest,reveil=poses[j:])
    nouveau=charger(dest)
    for n,o in {**eq,**fils}.items():
        if not np.allclose(fixe(nouveau,n).bounding_box(),o.bounding_box(),atol=.025):
            raise RuntimeError(f"Repère incorrect : {n}")
    ensemble=union([*eq.values(),*fils.values()])
    controles=[g for g in nouveau.geoms if nouveau.m.geom_bodyid[g] not in
               (nouveau.m.body("body_down_3dprint").id,nouveau.m.body("body_foot_3dprint").id)]
    bilan["mecanisme_vers_compartiment"]=nouveau.measure(ensemble,controles,3.1)
    bilan["mecanisme_vers_nouvelles_parois"]=nouveau.measure(union(etage),controles,3.1)
    bilan["surface_couvercle_mm2"]=etage[1].volume()/PAROI
    bilan["altitude_plancher_mm"]=FOND
    bilan["hauteur_ajoutee_mm"]=h
    bilan["volume_pieces_support_mm3"]={n:[round(v.volume(),3) for v in s.decompose() if v.volume()>.01] for n,s in appuis.items()}
    json_out("cycle.json",bilan)


if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    c=charger(SOURCE)
    if "chercher" in sys.argv: chercher(c)
    if "selection" in sys.argv: selection(c)
    for arg in (a for a in sys.argv[1:] if a not in ("chercher","cycle","selection")):
        h=float(arg)
        path=OUT/"recherche.json"
        choix=dict(json.loads(path.read_bytes())) if path.exists() else {}
        pose=choix.get(int(h),[[0,0,0,0]])[0][1:] if h==int(h) else [0,0,0]
        sel=OUT/"implantation.json"
        if sel.exists():
            retenu=json.loads(sel.read_bytes())
            if retenu["h"]==h: pose=retenu["pose"]
        construction=construire(c,h,pose)
        m=analyser(c,h,construction)
        print(h,sorted(m.items(),key=lambda v:v[1])[:16],flush=True)
        json_out(f"jeux-{h:g}.json",m)
        if "cycle" in sys.argv: rejouer(c,h,construction)
