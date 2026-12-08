"""Étude du logement du MakerMind et de la Servo 2040 équipée, six bielles Pollen."""
import argparse
import json
import os
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage, optimize
from scipy.spatial.transform import Rotation

from controle_goobay_hp import Cycle, goobay
from six_biellettes import CAO, M
from platine import equipement_servo, repere, placer, TROUS
from cao import exporter, union, boite, cyl
from verifier import geometrie, mj, verifier

ORIGINE = np.array([-85., -85., 0.])
PAS = 1.25
SUPPORTS = {"platine_henge_servo", "contreplaque_henge_servo"}
CARTE = {"servo2040_cablee", "sortie_fils_jr", "fiches_jr", "vis_carte_S4", "sortie_bornier_servo"}
DOSSIER = CAO.parent/"build"/"six-pollen"
SOURCE = DOSSIER/"lot"
SORTIE = DOSSIER/"implantation-commune"


def points(v,f,densite,rng):
    tri = v[f]
    a = np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
    sample = tri[rng.choice(len(f),size=int(a.sum()*densite/2)+1,p=a/a.sum())]
    uv = rng.random((len(sample),2))
    flip = uv.sum(1)>1
    uv[flip] = 1-uv[flip]
    return np.vstack([v,sample[:,0]+uv[:,0,None]*(sample[:,1]-sample[:,0])+uv[:,1,None]*(sample[:,2]-sample[:,0])])


def groupe(c,g):
    name = c.names[g]
    body = c.m.body(c.m.geom_bodyid[g]).name
    if name in CARTE|SUPPORTS or name.startswith(("fiche_usb_servo","patte-hp","hp_5w")):
        return None
    if name=="fil_option_dht22" or body in ("stewart_link_rod_4","dc15_a01_horn_dummy_4"):
        return "s4_dht"
    if body=="stewart_link_rod_5":
        return "s5"
    if body in ("stewart_link_rod","stewart_link_rod_6"):
        return "s1_s6"
    return "reste"


def interieur(forme):
    """Remplir les contours orientés de chaque tranche dans le repère du STL."""
    box=np.array(forme.bounding_box())
    base=np.floor(box[:2]/PAS)*PAS-PAS
    taille=(np.ceil((box[3:5]-base)/PAS).astype(int)+2).tolist()
    pts=[]
    for z in np.arange(box[2]+PAS/2,box[5],PAS):
        image=Image.new("1",taille)
        dessin=ImageDraw.Draw(image)
        contours=[]
        for poly in forme.slice(z).to_polygons():
            suivant=np.roll(poly,-1,axis=0)
            aire=np.sum(poly[:,0]*suivant[:,1]-poly[:,1]*suivant[:,0])
            contours.append((aire,poly))
        for aire,poly in sorted(contours,key=lambda a:-abs(a[0])):
            xy=np.rint((poly-base)/PAS).astype(int)
            dessin.polygon(list(map(tuple,xy)),fill=int(aire>0))
        y,x=np.nonzero(np.asarray(image))
        pts.append(np.c_[base[0]+x*PAS,base[1]+y*PAS,np.full(len(x),z)])
    return np.vstack(pts) if pts else np.empty((0,3))


def empreintes(c):
    rng=np.random.default_rng(815)
    grilles={n:np.zeros((137,137,137),bool) for n in ("reste","s1_s6","s4_dht","s5")}
    for g in c.geoms:
        label=groupe(c,g)
        if label is None:
            continue
        pts=points(*geometrie(c.m,g),1.7,rng)
        if not any(k in c.names[g] for k in ("3dprint","platine","contreplaque")):
            pts=np.vstack([pts,interieur(c.shapes[g])])
        for rot,pos in c.phases.values():
            rs,ts=rot[:,g],pos[:,g]
            mobile=np.ptp(ts,axis=0).max()>.01 or np.ptp(rs,axis=0).max()>.0001
            indices=np.unique(np.linspace(0,len(ts)-1,45,dtype=int)) if mobile else [0]
            for i in indices:
                xyz=np.rint((pts@rs[i].T+ts[i]-ORIGINE)/PAS).astype(int)
                xyz=xyz[((xyz>=0)&(xyz<137)).all(1)]
                grilles[label][tuple(xyz.T)]=True
    for k,grid in grilles.items():
        signed=(ndimage.distance_transform_edt(~grid)-ndimage.distance_transform_edt(grid))*PAS
        np.save(SORTIE/(k+".npy"),signed.astype("float32"))


def nuage(shape,pas):
    mesh=shape.to_mesh()
    p=points(mesh.vert_properties[:,:3],mesh.tri_verts,.8,np.random.default_rng(42))
    _,index=np.unique(np.floor(p/pas),axis=0,return_index=True)
    return p[index]


def solides_carte(c):
    shapes=equipement_servo()
    shapes.pop("fiche_usb_servo")
    shapes["goobay"],shapes["depart_usb"]=goobay(-1)
    g=next(g for g in c.geoms if c.names[g]=="vis_carte_S4")
    rot,pos=c.phases["repos"]
    shapes["vis_carte_S4"]=c.shapes[g].transform(np.c_[rot[0,g],pos[0,g]])
    return shapes


def matrice(params,pivot):
    r=Rotation.from_euler("xyz",params[3:],degrees=True).as_matrix()
    return np.c_[r,pivot+np.array(params[:3])-r@pivot]


def champ(grille,pts):
    return ndimage.map_coordinates(grille,((pts-ORIGINE)/PAS).T,order=1,prefilter=False,mode="constant",cval=0.)


def cout(distances,seuil):
    # La pire distance prime sur la proportion de points en défaut.
    ecarts=np.maximum(0,seuil-distances)
    return ecarts.max()**2+4*np.mean(ecarts**2)


def recherche_carte(c,grilles,retour=0):
    formes=solides_carte(c)
    usb=nuage(formes["goobay"]+formes["depart_usb"],2.25)
    others=nuage(union(v for k,v in formes.items() if k not in ("goobay","depart_usb")),3.7)
    ensemble=np.vstack([usb,others])
    reste=np.minimum.reduce(list(grilles.values()))
    pivot,rep=repere("servo")
    demi=np.eye(3) if retour==0 else rep@Rotation.from_rotvec(np.eye(3)[retour-1]*np.pi).as_matrix()@rep.T
    ensemble=(ensemble-pivot)@demi.T+pivot
    def objectif(x):
        trans=matrice(x,pivot)
        p=ensemble@trans[:,:3].T+trans[:,3]
        u=p[:len(usb)]
        return (2*cout(champ(grilles["s5"],u),6)+2*cout(champ(grilles["s4_dht"],u),4.3)
                +3*cout(champ(reste,p),2.5)+.0015*np.sum(np.square(x)))
    bounds=[(-12,12),(-13,13),(-14,8),(-22,22),(-24,24),(-25,25)]
    res=optimize.differential_evolution(objectif,bounds,seed=773,popsize=7,maxiter=45,tol=.005)
    xyz=Rotation.from_matrix(matrice(res.x,pivot)[:,:3]@demi).as_euler("xyz",degrees=True)
    return float(res.fun),[*res.x[:3],*xyz]


def recherche_hp(c,grilles,params):
    # Introduire la carte réellement déplacée dans le champ d'obstacles du HP.
    pivot,_=repere("servo")
    trans=matrice(params,pivot)
    pts=nuage(union(solides_carte(c).values()).transform(trans),.75)
    grille=np.zeros_like(grilles["reste"],dtype=bool)
    xyz=np.rint((pts-ORIGINE)/PAS).astype(int)
    grille[tuple(xyz.T)]=True
    total=np.minimum.reduce([*grilles.values(),ndimage.distance_transform_edt(~grille)*PAS])
    hp=M.cylinder(23.8,25,25,96,center=True)
    pts=nuage(hp,3.8)
    # Points intérieurs pour pénaliser une pièce mince traversant le cylindre.
    pts=np.vstack([pts,pts*.72,pts*.37])
    def objectif(x):
        r=Rotation.from_euler("ZY",x[3:],degrees=True).as_matrix()
        p=pts@r.T+x[:3]
        return (4*cout(champ(grilles["s1_s6"],p),4.7)+cout(champ(total,p),4.)
                +max(0,np.linalg.norm(x[:2])-59)**2)
    domaines=[((-27,10),(-13,13),(78,111)),((10,53),(10,54),(62,120)),
              ((10,53),(-54,-10),(62,120)),((-52,-15),(-44,44),(40,110)),
              ((-35,40),(-54,54),(30,70))]
    results=[]
    for i,axes in enumerate(domaines):
        res=optimize.differential_evolution(objectif,[*axes,(-180,180),(-90,90)],seed=82+i,
                    popsize=6,maxiter=32,tol=.003)
        results.append((float(res.fun),res.x.tolist()))
    return sorted(results)


def charge():
    with np.load(DOSSIER/"goobay-hp"/"poses.npz") as p:
        return Cycle(SOURCE,p)


def controles_carte(c,params,dossier=SORTIE):
    p,_=repere("servo")
    t=matrice(params,p)
    obstacles=[g for g in c.geoms if groupe(c,g) is not None or c.names[g] in SUPPORTS]
    for k,obj in solides_carte(c).items():
        seuil=7. if k in ("goobay","depart_usb") else 3.08
        rapport=c.measure(obj.transform(t),obstacles,seuil)
        (dossier/(k+"-jeux.json")).write_text(json.dumps(rapport,indent=2))


def logement():
    # Bague d'essai à trois oreilles vissées. La portée de 0,7 mm se trouve
    # sur la face du rebord métallique. Le saladier et ses cosses restent accessibles.
    forme=cyl(0,0,26.8,9.5,13.3)-cyl(0,0,25.35,9.4,11.9)-cyl(0,0,24.3,11.85,13.4)
    for angle in (30,150,270):
        bloc=M.batch_hull([cyl(25,0,1.8,9.5,12),cyl(28.7,0,2.4,9.5,12)])
        forme+=(bloc-cyl(28.7,0,1.1,9.4,12.1)).rotate([0,0,angle])
    return forme


def cadrage_logement(c):
    p=json.loads((SORTIE/"hp.json").read_bytes())[0][1]
    r=Rotation.from_euler("ZY",p[3:],degrees=True).as_matrix()
    origine=c.phases
    c.phases={ph:(rs[::16],ts[::16]) for ph,(rs,ts) in origine.items()}
    # Les anciens appuis doivent être redessinés ; identifier d'abord un côté
    # et des oreilles qui passent vis-à-vis du mécanisme et du reste du matériel.
    obstacles=[g for g in c.geoms if groupe(c,g) is not None]
    essais=[]
    try:
        for flip in (0,180):
            for angle in (0,30,60,90):
                local=Rotation.from_euler("XZ",[flip,angle],degrees=True).as_matrix()
                obj=logement().transform(np.c_[r@local,p[:3]])
                mesures=c.measure(obj,obstacles,3.8)
                borne=min([3.77]+[v["min_borne_mm"] for row in mesures.values() for v in row.values()])
                essais.append((borne,flip,angle))
    finally:
        c.phases=origine
    essais.sort(reverse=True)
    (SORTIE/"orientation-logement.json").write_text(json.dumps(essais,indent=2))


def logement_oriente():
    fichier=SORTIE/"orientation-logement.json"
    if not fichier.exists():
        return logement()
    _,flip,angle=json.loads(fichier.read_bytes())[0]
    r=Rotation.from_euler("XZ",[flip,angle],degrees=True).as_matrix()
    return logement().transform(np.c_[r,np.zeros(3)])


def poches_hp(c):
    """Essayer le fraisage du logement sur les véritables maillages des deux platines."""
    pose=json.loads((SORTIE/"hp.json").read_bytes())[0][1]
    thp=np.c_[Rotation.from_euler("ZY",pose[3:],degrees=True).as_matrix(),pose[:3]]
    jeu=1.2
    outil=cyl(0,0,25+jeu,-11.9-jeu,11.9+jeu)+logement_oriente().minkowski_sum(M.sphere(jeu,16))
    outil=outil.transform(thp)
    mesures={}
    for nom in sorted(SUPPORTS):
        g=next(g for g in c.geoms if c.names[g]==nom)
        rs,ts=c.phases["repos"]
        origine=c.shapes[g].transform(np.c_[rs[0,g],ts[0,g]])
        apres=origine-outil
        morceaux=sorted((s.volume() for s in apres.decompose() if s.volume()>.01),reverse=True)
        mesures[nom]=dict(volume_enleve_mm3=origine.volume()-apres.volume(),
                          volumes_avant_mm3=sorted([s.volume() for s in origine.decompose() if s.volume()>.01],reverse=True),
                          volumes_apres_mm3=morceaux)
        exporter(SORTIE/(nom+"-poche-essai.stl"),apres)
    (SORTIE/"decoupe-platines.json").write_text(json.dumps(mesures,indent=2))


def implantation_conjointe(c,grilles):
    """Essayer le flanc opposé en conservant la place du HP dès la recherche de la carte."""
    formes=solides_carte(c)
    usb=nuage(formes["goobay"]+formes["depart_usb"],1.8)
    composants=nuage(union(v for k,v in formes.items() if k not in ("goobay","depart_usb")),2.7)
    p0,r0=repere("servo")
    total=np.minimum.reduce(list(grilles.values()))
    # Cylindre plein et rebord du berceau dans l'objectif dès la sélection.
    # Axe du haut-parleur orienté depuis l'aimant vers la membrane.
    hp0=np.array([-8.5,1.,88.,-15.,-8.3])
    def dist_hp(pts,h):
        ax=Rotation.from_euler("ZY",h[3:],degrees=True).as_matrix()[:,2]
        v=pts-h[:3]
        z=v@ax
        rho=np.sqrt(np.maximum(0,(v*v).sum(1)-z*z))
        dr=rho-25.
        dz=np.abs(z)-11.9
        return np.hypot(np.maximum(dr,0),np.maximum(dz,0))+np.minimum(np.maximum(dr,dz),0)
    def penalite(d,seuil):
        bad=np.maximum(0,seuil-d)
        return bad.max()**2+3*np.mean(bad**2)
    even=np.vstack([usb,composants])-p0
    choix=[]
    configurations=[(False,0),(False,2),(True,0),(True,1),(True,2),(True,3)]
    for oppose,flip in configurations:
        demi=np.eye(3) if not flip else r0@Rotation.from_rotvec(np.eye(3)[flip-1]*np.pi).as_matrix()@r0.T
        if oppose:
            demi=Rotation.from_euler("z",180,degrees=True).as_matrix()@demi
        centre=p0.copy()
        if oppose:
            centre[:2]*=-1
        local=even@demi.T
        def objectif(x):
            r=Rotation.from_euler("xyz",x[3:],degrees=True).as_matrix()
            p=local@r.T+centre+x[:3]
            u=p[:len(usb)]
            return (3*penalite(champ(grilles["s5"],u),6.2)+3*penalite(champ(grilles["s4_dht"],u),4.8)
                    +2*penalite(champ(total,p),3.7)+2*penalite(dist_hp(p,hp0),3.7))
        res=optimize.differential_evolution(objectif,[(-18,18),(-18,18),(-13,10),(-27,27),(-25,25),(-26,26)],
                      seed=941+flip,popsize=7,maxiter=45,tol=.005)
        r=Rotation.from_euler("xyz",res.x[3:],degrees=True).as_matrix()@demi
        params=[*(res.x[:3]+centre-p0),*Rotation.from_matrix(r).as_euler("xyz",degrees=True)]
        choix.append([float(res.fun),params,oppose,flip])
    choix.sort(key=lambda t:t[0])
    (SORTIE/"comparaison-conjointe.json").write_text(json.dumps(choix,indent=2))
    (SORTIE/"carte.json").write_text(json.dumps(choix[0][1]))


def affinage(grilles):
    """Écarter les volumes traversés par la carte avec des témoins des deux côtés.

    On calcule ici la distance signée des obstacles dans le repère des connecteurs.
    Une intersection au cœur de la carte est ainsi pénalisée même si ses faces
    émergent de part et d'autre d'une biellette ou d'un moteur.
    """
    centre,rep=repere("servo")
    hp=json.loads((SORTIE/"hp.json").read_bytes())[0][1]
    r=Rotation.from_euler("ZY",hp[3:],degrees=True).as_matrix()
    forme=(M.cylinder(23.8,25,25,96,center=True)+logement()).transform(np.c_[r,hp[:3]])
    nuages={k:ORIGINE+PAS*2*np.argwhere(v[::2,::2,::2]<=0) for k,v in grilles.items()}
    nuages["hp"]=nuage(forme,2.)
    def boite_signee(p,bas,haut):
        d=np.maximum(bas-p,p-haut)
        return np.linalg.norm(np.maximum(0,d),axis=1)+np.minimum(d.max(1),0)
    def ecarts(x,monde,groupes,base):
        rot=Rotation.from_euler("xyz",x[:3],degrees=True).as_matrix()@base
        p=(monde-centre-x[3:6])@rot@rep
        b=boite_signee(p,np.array([-31,-21,-2]),np.array([31,21,10]))
        for bas,haut in [([25,2,0],[40,14,10]),([-22.5,13,2.54],[22.5,21.2,16.64]),
                         ([-23,12.5,16.64],[23,22,25])]:
            b=np.minimum(b,boite_signee(p,np.array(bas),np.array(haut)))
        rho=np.hypot(p[:,0]+37.05,p[:,2]-3.2)
        u=boite_signee(p,np.array([-33.4,-5.7,0]),np.array([-31,5.7,6.4]))
        for a,bout,rad in [(-17,7.1,5.1),(-24,-17,4.1),(-36,-24,2.675)]:
            dy=np.maximum(a-p[:,1],p[:,1]-bout)
            dr=rho-rad
            u=np.minimum(u,np.hypot(np.maximum(0,dy),np.maximum(0,dr))+np.minimum(0,np.maximum(dy,dr)))
        # 0=reste, 1=S4/DHT, 2=S5, 3=S1/S6, 4=HP.
        return np.minimum(b-np.choose(groupes,[1.4,3.8,1.4,1.4,3.5]),
                          u-np.choose(groupes,[1.4,3.8,5.8,1.4,3.5]))
    resultats=[]
    for oppose,flip in [(False,0),(False,2),(False,3),(True,0),(True,2)]:
        base=np.eye(3) if not flip else rep@Rotation.from_rotvec(np.eye(3)[flip-1]*np.pi).as_matrix()@rep.T
        delta=np.zeros(3)
        if oppose:
            base=Rotation.from_euler("z",180,degrees=True).as_matrix()@base
            delta[:2]=-2*centre[:2]
        pts=[]; ids=[]
        for j,k in enumerate(("reste","s4_dht","s5","s1_s6","hp")):
            n=nuages[k]
            n=n[np.linalg.norm(n-centre-delta,axis=1)<77]
            pts.append(n); ids.extend([j]*len(n))
        pts=np.vstack(pts); ids=np.array(ids)
        x=np.r_[np.zeros(3),delta,0.]
        actif=np.empty(0,dtype=int)
        meilleur=(-np.inf,None)
        limites=[(-32,32)]*3+[(d-17,d+17) for d in delta]+[(0,50)]
        for _ in range(13):
            gaps=ecarts(x,pts,ids,base)
            if gaps.min()>meilleur[0]:
                meilleur=(float(gaps.min()),x.copy())
            proches=[]
            for j in np.unique(ids):
                bloc=np.flatnonzero(ids==j)
                candidats=bloc[np.argsort(gaps[bloc])[:100]]
                selection=[]
                for idx in candidats:
                    if all(np.linalg.norm(pts[idx]-pts[v])>4 for v in selection):
                        selection.append(idx)
                        if len(selection)==6:
                            break
                proches.extend(selection)
            actif=np.unique(np.r_[actif,proches]).astype(int)
            x[-1]=max(0.,-gaps.min()+.01)
            def contraintes(v):
                return ecarts(v,pts[actif],ids[actif],base)+v[6]
            res=optimize.minimize(lambda v:v[6]+.00003*np.dot(v[:3],v[:3])+.0001*np.sum((v[3:6]-delta)**2),
                                  x,method="SLSQP",bounds=limites,constraints=[dict(type="ineq",fun=contraintes)],
                                  options=dict(maxiter=45,ftol=1e-5))
            if np.linalg.norm(res.x[:6]-x[:6])<.01:
                break
            x=res.x
        score,best=meilleur
        rot=Rotation.from_euler("xyz",best[:3],degrees=True).as_matrix()@base
        params=[*best[3:6],*Rotation.from_matrix(rot).as_euler("xyz",degrees=True)]
        resultats.append((score,params,oppose,flip))
        print(score,params,flush=True)
    resultats.sort(reverse=True)
    (SORTIE/"affinage.json").write_text(json.dumps(resultats,indent=2))
    (SORTIE/"carte.json").write_text(json.dumps(resultats[0][1]))


def rotation_locale(grilles):
    """Chercher près des trous actuels, en imposant en premier le dégagement USB."""
    nuages={k:ORIGINE+PAS*np.argwhere(v<=0) for k,v in grilles.items() if k in ("s5","s4_dht")}
    pivot,rep=repere("servo")
    axe=pivot+rep@np.array([-37.,-11.,3.2])
    reste=np.minimum.reduce(list(grilles.values()))
    # La distance signée à l'enveloppe (à partir du câble vers les obstacles
    # et des obstacles vers le câble) est revérifiée ensuite sur les surfaces CAO.
    formes=equipement_servo()
    formes.pop("fiche_usb_servo")
    e=nuage(union(formes.values()),2.8)-pivot
    nuages={k:v[np.linalg.norm(v-axe,axis=1)<44][::3] for k,v in nuages.items()}
    def objectif(x):
        trans=matrice(x,pivot)
        p=e@trans[:,:3].T+pivot+x[:3]
        score=.0009*np.dot(x,x)+.4*cout(champ(reste,p),1.6)
        for k,world in nuages.items():
            v=(world-pivot-x[:3])@trans[:,:3]@rep
            rho=np.hypot(v[:,0]+37.05,v[:,2]-3.2)
            a=np.maximum(np.array([-33.4,-5.7,0])-v,v-np.array([-31,5.7,6.4]))
            gap=np.linalg.norm(np.maximum(a,0),axis=1)+np.minimum(0,a.max(1))
            for lo,hi,rad in [(-17,7.1,5.1),(-24,-17,4.1),(-36,-24,2.675)]:
                dr=rho-rad
                dy=np.maximum(lo-v[:,1],v[:,1]-hi)
                gap=np.minimum(gap,np.hypot(np.maximum(0,dr),np.maximum(0,dy))+np.minimum(0,np.maximum(dr,dy)))
            score+=15*max(0,(6.4 if k=="s5" else 4.7)-gap.min())**2
        return score
    res=optimize.differential_evolution(objectif,[(-8,8),(-9,9),(-8,8),(-25,25),(-25,25),(-25,25)],
                                        seed=7,popsize=7,maxiter=53,tol=.003)
    (SORTIE/"carte.json").write_text(json.dumps(res.x.tolist()))


def corriger_course(c,params):
    """Conserver la correction locale la plus courte qui dégage la fiche sur le cycle."""
    formes=solides_carte(c)
    usb=formes["goobay"]+formes["depart_usb"]
    p,_=repere("servo")
    vises=[g for g in c.geoms if groupe(c,g) in ("s4_dht","s5")]
    rot=Rotation.from_euler("xyz",params[3:],degrees=True)
    def essai(f):
        x=[*(np.array(params[:3])*f),*Rotation.from_rotvec(f*rot.as_rotvec()).as_euler("xyz",degrees=True)]
        mesure=c.measure(usb.transform(matrice(x,p)),vises,5.25)
        minimum=lambda pred:min([5.22]+[v["min_borne_mm"] for row in mesure.values() for k,v in row.items() if pred(k)])
        s5=minimum(lambda k:"stewart_link_rod_5/" in k)
        s4=minimum(lambda k:"stewart_link_rod_5/" not in k and k!="fil_option_dht22")
        dht=minimum(lambda k:k=="fil_option_dht22")
        return min(s5-4.98,s4-3,dht-3)>=0,x,[s5,s4,dht]
    tests=[]
    for f in (.35,.50,.65,.8,1.):
        ok,x,mesure=essai(f)
        tests.append(dict(fraction=f,positions=x,jeux_mm=mesure,conforme=bool(ok)))
        if ok:
            (SORTIE/"carte.json").write_text(json.dumps(x))
            break
    (SORTIE/"course-locale.json").write_text(json.dumps(tests,indent=2))


def cadre_carte():
    cadre=boite([-30.5,-20.4,-4.2],[30.5,20.4,-2.4])-boite([-26,-15.8,-5],[26,15.8,-2.3])
    for x,y in TROUS:
        cadre+=cyl(x,y,2.8,-4.2,0)
        cadre-=cyl(x,y,1.03,-5,.5)
    return placer("servo",cadre)


def scene_essai(c,params,carte=None):
    p,_=repere("servo")
    t=matrice(params,p)
    pose=json.loads((SORTIE/"hp.json").read_bytes())[0][1]
    thp=np.c_[Rotation.from_euler("ZY",pose[3:],degrees=True).as_matrix(),pose[:3]]
    equipement=solides_carte(c) if carte is None else carte
    objets={nom:forme.transform(t) for nom,forme in equipement.items()}
    objets["cadre_carte_essai"]=cadre_carte().transform(t)
    objets["hp_5w_gabarit"]=M.cylinder(23.8,25,25,128,center=True).transform(thp)
    objets["bague_hp_essai"]=logement_oriente().transform(thp)
    if (SORTIE/"decoupe-platines.json").exists():
        from poche_dht import lire_stl
        for nom in SUPPORTS:
            objets[nom]=lire_stl(SORTIE/(nom+"-poche-essai.stl"))
    objets["fiche_usb_servo"]=objets.pop("goobay")
    modele=c.m
    d=mj.MjData(modele)
    mj.mj_forward(modele,d)
    base=d.body("body_down_3dprint")
    inv=base.xmat.reshape(3,3).T
    vers_corps=np.c_[inv,-inv@(base.xpos*1000)]
    robot=ET.parse(SOURCE/"robot.xml")
    assets=robot.find("asset")
    for asset in assets.findall("*[@file]"):
        asset.set("file",Path(os.path.relpath(SOURCE/asset.get("file"),SORTIE)).as_posix())
    torse=robot.find(".//body[@name='body_down_3dprint']")
    for elem in list(torse.findall("geom")):
        if elem.get("name","").startswith("patte-hp") or elem.get("name") in objets:
            torse.remove(elem)
    for nom,forme in objets.items():
        nom_mesh="essai_"+nom
        path=SORTIE/(nom_mesh+".stl")
        exporter(path,forme.transform(vers_corps))
        ET.SubElement(assets,"mesh",name=nom_mesh,file=path.name,scale=".001 .001 .001")
        ET.SubElement(torse,"geom",name=nom,type="mesh",mesh=nom_mesh,mass="0",group="1",contype="0",conaffinity="0")
    robot.write(SORTIE/"robot.xml",encoding="utf-8")
    scene=ET.parse(SOURCE/"scene.xml")
    scene.write(SORTIE/"scene.xml",encoding="utf-8")
    poses,repos,bilan=[],[],{}
    verifier(poses,True,str((SORTIE/"scene.xml").resolve()),bilan,repos,pose_video=True)
    i,j=bilan["debut_descente"],bilan["debut_reveil"]
    phases=dict(descente=poses[i:j],repos=repos,reveil=poses[j:])
    np.savez(SORTIE/"cycle-essai.npz",**phases)
    with np.load(DOSSIER/"goobay-hp"/"poses.npz") as reference:
        bilan["ecart_qpos_max"]={k:float(np.max(np.abs(v-reference[k]))) for k,v in phases.items()}
    (SORTIE/"cycle-essai.json").write_text(json.dumps(bilan,indent=2))
    obstacles=[g for g in c.geoms if groupe(c,g) is not None or c.names[g] in SUPPORTS]
    if max(bilan["ecart_qpos_max"].values())>1e-8:
        raise ValueError("Recalculer les balayages sur les nouvelles poses")
    (SORTIE/"cadre-jeux.json").write_text(json.dumps(c.measure(objets["cadre_carte_essai"],obstacles,3.2),indent=2))


def controles_hp(c):
    sites=json.loads((SORTIE/"hp.json").read_bytes())
    obstacles=[g for g in c.geoms if groupe(c,g) is not None or c.names[g] in SUPPORTS]
    formes=solides_carte(c)
    p,_=repere("servo")
    carte=union(formes.values()).transform(matrice(json.loads((SORTIE/"carte.json").read_bytes()),p))
    for i,(_,params) in enumerate(sites):
        r=Rotation.from_euler("ZY",params[3:],degrees=True).as_matrix()
        t=np.c_[r,params[:3]]
        for nom,piece in [("hp",M.cylinder(23.8,25,25,128,center=True)),("logement",logement_oriente())]:
            obj=piece.transform(t)
            rapport=c.measure(obj,obstacles,3.2)
            rapport["carte_deplacee_mm"]=obj.min_gap(carte,12)
            (SORTIE/f"site-{i}-{nom}.json").write_text(json.dumps(rapport,indent=2))
        print(i,flush=True)


def marges(c,params):
    p,_=repere("servo")
    t=matrice(params,p)
    ph=json.loads((SORTIE/"hp.json").read_bytes())[0][1]
    thp=np.c_[Rotation.from_euler("ZY",ph[3:],degrees=True).as_matrix(),ph[:3]]
    hp=M.cylinder(23.8,25,25,128,center=True).transform(thp)
    bague=logement_oriente().transform(thp)
    carte=solides_carte(c)
    objets={nom:piece.transform(t) for nom,piece in carte.items()}
    hp_rods=[g for g in c.geoms if groupe(c,g)=="s1_s6"]
    # La bague et l'enveloppe du HP sont mesurées ensemble. Distinguer les
    # fils, la carte et les broches lorsqu'une collision apparaît entre les deux implantations.
    mesure=c.measure(hp+bague,hp_rods,12.)
    rapport={"hp_et_bague_bielles":mesure,"seuil_balayage_mm":12,
             "hp_vers_equipement":{}}
    for nom,forme in objets.items():
        rapport["hp_vers_equipement"][nom]=dict(
            distance_mm=float(hp.min_gap(forme,30)),
            intersection_mm3=float(abs((hp^forme).volume())),
            bague_distance_mm=float(bague.min_gap(forme,30)))
    g4=[g for g in c.geoms if groupe(c,g) in ("s4_dht","s5")]
    rapport["fiche_et_depart_usb"]=c.measure(objets["goobay"]+objets["depart_usb"],g4,12.)
    # Deux témoins fins pour lesquels le profil axial inconnu du saladier ne joue pas.
    temoin=(cyl(0,0,25,11.4,11.9)-cyl(0,0,23,11.3,12))+cyl(0,0,10.5,-11.9,-11.4)
    path=SORTIE/"orientation-logement.json"
    if path.exists():
        _,flip,angle=json.loads(path.read_bytes())[0]
        temoin=temoin.transform(np.c_[Rotation.from_euler("XZ",[flip,angle],degrees=True).as_matrix(),np.zeros(3)])
    temoin=temoin.transform(thp)
    rapport["temoins_vers_equipement_mm"]={k:float(temoin.min_gap(v,15)) for k,v in objets.items()}
    (SORTIE/"marges-ciblees.json").write_text(json.dumps(rapport,indent=2))


def reception():
    """Relire les STL de la scène effectivement rejouée pour la décision d'achat."""
    with np.load(SORTIE/"cycle-essai.npz") as poses:
        c=Cycle(SORTIE,poses)
    def nomme(n):
        return next(g for g in c.geoms if c.names[g]==n)
    def fixe(n):
        g=nomme(n)
        rs,ts=c.phases["repos"]
        return c.shapes[g].transform(np.c_[rs[0,g],ts[0,g]])
    usb=fixe("fiche_usb_servo")+fixe("depart_usb")
    hp=fixe("hp_5w_gabarit")+fixe("bague_hp_essai")
    cibles=[g for g in c.geoms if groupe(c,g) in ("s4_dht","s5")]
    mobiles=[g for g in c.geoms if c.m.body(c.m.geom_bodyid[g]).name.startswith(("stewart_link_rod","dc15_a01_horn_dummy"))]
    rapport={"seuil_mm":12, "cycle":json.loads((SORTIE/"cycle-essai.json").read_bytes()),
             "carte_delta_xyz_mm_et_angles_xyz_deg":json.loads((SORTIE/"carte.json").read_bytes()),
             "hp_centre_mm_et_angles_ZY_deg":json.loads((SORTIE/"hp.json").read_bytes())[0][1],
             "bague_rotations_XZ_deg":json.loads((SORTIE/"orientation-logement.json").read_bytes())[0][1:],
             "goobay_et_depart_usb":c.measure(usb,cibles,12),
             "makermind_et_bague":c.measure(hp,[g for g in c.geoms if groupe(c,g)=="s1_s6"],12),
             "fil_dht22_vers_mecanisme":c.measure(fixe("fil_option_dht22"),mobiles,6.1),
             "carte_vers_mecanisme":c.measure(fixe("servo2040_cablee"),mobiles,3.06),
             "decoupe_essai":json.loads((SORTIE/"decoupe-platines.json").read_bytes()),
             "carte_vers_hp_mm":float(fixe("servo2040_cablee").min_gap(hp,20))}
    (SORTIE/"reception.json").write_text(json.dumps(rapport,indent=2))


def main(mode):
    SORTIE.mkdir(exist_ok=True)
    if mode=="reception":
        reception()
        return
    c=charge()
    if mode=="champs":
        empreintes(c)
        return
    champs={k:np.load(SORTIE/(k+".npy")) for k in ("reste","s4_dht","s5","s1_s6")}
    if mode=="carte":
        trials=[recherche_carte(c,champs,retour) for retour in range(4)]
        (SORTIE/"orientations.json").write_text(json.dumps(trials,indent=2))
        (SORTIE/"carte.json").write_text(json.dumps(min(trials)[1]))
        return
    if mode=="conjointe":
        implantation_conjointe(c,champs)
        return
    if mode=="affinage":
        affinage(champs)
        return
    if mode=="locale":
        rotation_locale(champs)
        return
    params=json.loads((SORTIE/"carte.json").read_bytes())
    if mode=="hp":
        (SORTIE/"hp.json").write_text(json.dumps(recherche_hp(c,champs,params),indent=2))
    elif mode=="controle-carte":
        controles_carte(c,params)
    elif mode.startswith("carte-retour-"):
        i=int(mode[-1])
        dossier=SORTIE/f"retour-{i}"
        dossier.mkdir(exist_ok=True)
        params=json.loads((SORTIE/"orientations.json").read_bytes())[i][1]
        controles_carte(c,params,dossier)
    elif mode=="controle-hp":
        controles_hp(c)
    elif mode=="cycle":
        scene_essai(c,params)
    elif mode=="marges":
        marges(c,params)
    elif mode=="bague":
        cadrage_logement(c)
    elif mode=="poches":
        poches_hp(c)
    elif mode=="course":
        corriger_course(c,params)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("champs","carte","conjointe","affinage","locale","course","hp","controle-carte","controle-hp","cycle","marges","bague","poches","reception",
                                    "carte-retour-1","carte-retour-2","carte-retour-3"))
    main(cli.parse_args().mode)
