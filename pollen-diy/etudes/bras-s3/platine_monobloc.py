"""Rechercher une place pour la carte équipée et reconstruire la contre-plaque."""
import argparse
import json
from itertools import product
from pathlib import Path
import shutil

import numpy as np
from scipy import ndimage, optimize, signal, sparse
from scipy.spatial import ConvexHull, cKDTree
from scipy.spatial.transform import Rotation

import implantation_six as precedent
from implantation_six import CAO, M, ORIGINE, PAS, Cycle, repere, union, exporter
from poche_dht import lire_stl
from cao import tube

REF=precedent.SORTIE
OUT=REF.parent/"monobloc"
STEP=2.5


def charger():
    with np.load(REF/"cycle-essai.npz") as p:
        return Cycle(REF,p)


def fixe(c,nom):
    g=next(g for g in c.geoms if c.names[g]==nom)
    rs,ts=c.phases["repos"]
    return c.shapes[g].transform(np.c_[rs[0,g],ts[0,g]])


def ecrire(nom,contenu):
    (OUT/nom).write_text(json.dumps(contenu,ensure_ascii=False,indent=2)+"\n","utf8")


def lire(nom):
    return json.loads((OUT/nom).read_bytes())


def grille_solide(forme,dimensions):
    grille=np.zeros(dimensions,bool)
    pts=np.vstack([precedent.interieur(forme),precedent.nuage(forme,1.)])
    ij=np.rint((pts-ORIGINE)/STEP).astype(int)
    ij=ij[((ij>=0)&(ij<dimensions)).all(1)]
    grille[tuple(ij.T)]=True
    return grille


def champs(c):
    # Les empreintes précédentes contiennent les mécanismes en mouvement et le DHT22.
    bruts={k:np.load(REF/(k+".npy"))[::2,::2,::2] for k in ("reste","s5","s4_dht","s1_s6")}
    dims=bruts["reste"].shape
    hp=fixe(c,"hp_5w_gabarit")+fixe(c,"bague_hp_essai")
    grille_hp=grille_solide(hp,dims)
    grille_platine=grille_solide(fixe(c,"platine_henge_servo"),dims)
    # L'enveloppe extérieure dépend de la hauteur. La coque forme des contours
    # ouverts au cou ; l'enveloppe convexe par tranche y borne la recherche.
    coque=[c.shapes[g].transform(np.c_[c.phases["repos"][0][0,g],c.phases["repos"][1][0,g]])
           for g in c.geoms if c.names[g].split("/")[-1] in ("body_top_3dprint","body_down_3dprint","body_foot_3dprint")]
    xy=np.indices(dims[:2]).reshape(2,-1).T*STEP+ORIGINE[:2]
    ext=np.ones(dims,bool)
    for k in range(dims[2]):
        contours=[poly for s in coque for poly in s.slice(k*STEP).to_polygons()]
        if contours:
            pts=np.concatenate(contours)
            if len(pts)<3: continue
            eq=ConvexHull(pts).equations
            ext[:,:,k]=((xy@eq[:,:2].T+eq[:,2]).max(1)>-1).reshape(dims[:2])
    terrain=(np.minimum.reduce(list(bruts.values()))<=0)|grille_hp|grille_platine|ext
    def signe(mask):
        ferme=ndimage.binary_closing(mask,iterations=1)|mask
        return ((ndimage.distance_transform_edt(~ferme)-ndimage.distance_transform_edt(ferme))*STEP).astype("float32")
    # Les champs individuels servent aussi aux contrôles ciblés du connecteur.
    np.savez(OUT/"champs.npz",tous=signe(terrain),hp=signe(grille_hp),
             s4=bruts["s4_dht"],s5=bruts["s5"],exterieur=ext)


def carte_locale(c):
    p,r=repere("servo")
    inv=np.c_[r.T,-r.T@p]
    formes=precedent.solides_carte(precedent.charge())
    formes["cadre"]=precedent.cadre_carte()
    return {k:v.transform(inv) for k,v in formes.items()}


def occ_points(obj):
    return np.vstack([precedent.interieur(obj),precedent.nuage(obj,1.)])


def cables_existants(dims):
    grille=np.zeros(dims,bool)
    for cable in json.loads((CAO/"passages-branches.json").read_bytes()):
        if cable["de"]=="jonction tête":
            continue
        route=[cable["sorties_prises_mm"][0],*cable["points_mm"],*cable.get("raccord_ext_mm",[]),
               *cable.get("raccord_usb_mm",[]),cable["sorties_prises_mm"][1]]
        pts=np.concatenate([np.linspace(a,b,2+int(np.linalg.norm(np.subtract(b,a))))
                            for a,b in zip(route,route[1:])])
        ij=np.rint((pts-ORIGINE)/STEP).astype(int)
        ij=ij[((ij>=0)&(ij<dims)).all(1)]
        if len(ij):
            mask=np.zeros(dims,bool)
            mask[tuple(ij.T)]=True
            grille|=ndimage.distance_transform_edt(~mask)*STEP<=cable["rayon_enveloppe_mm"]+1.25
    return grille


def relier(c, apres_poche=False, degager_s2=False):
    """Relier les volumes utiles par des nervures à l'extérieur du logement du HP."""
    nom="contreplaque_henge_servo"
    origine=lire_stl(REF/(nom+"-poche-essai.stl"))
    dossier=OUT
    carte=None
    if apres_poche:
        dossier=OUT/"pontage-apres-poche"
        dossier.mkdir(exist_ok=True)
        _,_,p,q,_=montage_choisi()
        t=np.c_[Rotation.from_quat(q).as_matrix(),p]
        formes=carte_locale(c)
        carte=union(formes.values()).transform(t)
        # La pièce est démontable avec la carte. Réserver aussi son volume
        # fonctionnel lorsque l'on reconnecte les ancrages après la découpe.
        outil=union(o.hull().minkowski_sum(M.sphere(3.3,18)).transform(t)
                    for v in formes.values() for o in v.decompose() if o.volume()>.01)
        origine=lire_stl(OUT/"contreplaque.stl")-outil
    parties=sorted((s for s in origine.decompose() if s.volume()>1),key=lambda s:-s.volume())
    eclats=[]
    if degager_s2:
        # La poche laisse une languette isolée de 1,8 mm d'épaisseur en son bord.
        eclats=[s for s in parties if s.volume()<25 and np.diff(np.asarray(s.bounding_box()).reshape(2,3),axis=0).min()<2.]
        parties=[s for s in parties if s not in eclats]
    if not apres_poche and len(parties)!=3: raise ValueError("Géométrie de référence modifiée")
    with np.load(OUT/"champs.npz") as f: marge=f["tous"]
    dims=marge.shape
    cc=cables_existants(dims)
    marge=np.minimum(marge,ndimage.distance_transform_edt(~cc)*STEP)
    if carte is not None:
        marge=np.minimum(marge,ndimage.distance_transform_edt(~grille_solide(carte,dims))*STEP)
    if degager_s2:
        branche=grille_solide(fixe(c,"mg90s_stewart_2"),dims)
        for g in c.geoms:
            if c.names[g] not in ("S2_adaptateur","S2_palonnier_fourni","S2_fixations_m2"): continue
            pts=occ_points(c.shapes[g])
            for rs,ts in c.phases.values():
                for i in np.linspace(0,len(ts)-1,20,dtype=int):
                    ij=np.rint((pts@rs[i,g].T+ts[i,g]-ORIGINE)/STEP).astype(int)
                    branche[tuple(ij.T)]=True
        distance_s2=ndimage.distance_transform_edt(~branche)*STEP
    xyz=np.moveaxis(np.indices(dims),0,-1)*STEP+ORIGINE
    zone=(xyz[:,:,:,2]>49)&(xyz[:,:,:,2]<128)&(np.linalg.norm(xyz[:,:,:,:2],axis=3)<74)
    # Empreintes des morceaux pour amorcer chaque nervure à l'intérieur de matière.
    masks=[grille_solide(s,dims) for s in parties]
    def graphe(libre):
        indexes=np.argwhere(libre)
        ids=np.full(dims,-1,dtype=int)
        ids[tuple(indexes.T)]=np.arange(len(indexes))
        lignes=[];colonnes=[];poids=[]
        for delta in product((-1,0,1),repeat=3):
            if delta<=(0,0,0): continue
            voisins=indexes+delta
            valide=((voisins>=0)&(voisins<dims)).all(1)
            a=np.flatnonzero(valide)
            b=ids[tuple(voisins[valide].T)]
            bons=b>=0
            a,b=a[bons],b[bons]
            cout=STEP*np.linalg.norm(delta)*(1+2/(1+np.minimum(marge[tuple(indexes[a].T)],marge[tuple(indexes[b].T)])))
            lignes.extend([a,b]);colonnes.extend([b,a]);poids.extend([cout,cout])
        return sparse.csr_matrix((np.concatenate(poids),(np.concatenate(lignes),np.concatenate(colonnes))),
                                  shape=(len(indexes),len(indexes))),indexes
    for seuil in (8.,6.5,5.,3.8,3.0,2.4,1.5):
        libre=(marge>=seuil)&zone
        if degager_s2: libre &= distance_s2>=6.5
        graph,idx=graphe(libre)
        # Sources et destinations sur les STLs, pas seulement dans leur boîte englobante.
        hits=[np.flatnonzero(mask[tuple(idx.T)]) for mask in masks]
        if not all(len(h) for h in hits): continue
        segments=[]
        atteints=[0]
        reste=set(range(1,len(parties)))
        while reste:
            dist,prev,_=sparse.csgraph.dijkstra(graph,indices=np.concatenate([hits[k] for k in atteints]),
                                                 min_only=True,return_predecessors=True)
            k=min(reste,key=lambda j:dist[hits[j]].min())
            n=hits[k][dist[hits[k]].argmin()]
            if not np.isfinite(dist[n]): break
            chaine=[n]
            while prev[chaine[-1]]>=0: chaine.append(prev[chaine[-1]])
            segments.append(ORIGINE+STEP*idx[chaine])
            atteints.append(k);reste.remove(k)
        if reste: continue
        poutres=[]
        for route in segments:
            # Recouvrement dans chaque pièce par un arrondi plein Ø4,8 mm.
            boule=M.sphere(2.4,24)
            poutres.extend(boule.translate(p) for p in route)
            poutres.extend(tube(a,b,2.4) for a,b in zip(route,route[1:]))
        pont=union(poutres)
        # Élargir le contact au bout de chaque nervure sur la matière conservée.
        for part in parties:
            if (part^pont).volume()>=18: continue
            inter=precedent.interieur(part)
            ends=[q for route in segments for q in (route[0],route[-1])]
            arbre=cKDTree(inter)
            q=min(ends,key=lambda e:arbre.query(e)[0])
            proches=inter[np.linalg.norm(inter-q,axis=1)<5.5]
            if not len(proches): continue
            candidats=proches[np.linspace(0,len(proches)-1,min(24,len(proches)),dtype=int)]
            joints=[M.batch_hull([M.sphere(2.4,24).translate(q),M.sphere(2.7,24).translate(v)]) for v in candidats]
            pont+=max(joints,key=lambda j:(j^part).volume())
        # Dégagement précis du rebord du HP et de sa bague après le calcul sur grille.
        dilatation=M.sphere(3.60,16)
        fenetres=[]
        for route in segments:
            bas=route.min(0)-10
            haut=route.max(0)+10
            fenetres.append(M.cube(haut-bas).translate(bas))
        def detourer(pont,obstacle):
            for fenetre in fenetres:
                proche=obstacle^fenetre
                if proche.is_empty(): continue
                for morceau in proche.decompose():
                    if morceau.volume()>.001:
                        pont-=morceau.hull().minkowski_sum(dilatation)
            return pont
        pont=detourer(pont,fixe(c,"hp_5w_gabarit"))
        pont=detourer(pont,fixe(c,"bague_hp_essai"))
        if carte is not None:
            pont=detourer(pont,carte)
        if degager_s2:
            pont=detourer(pont,fixe(c,"mg90s_stewart_2"))
            for g in c.geoms:
                if c.names[g] not in ("S2_adaptateur","S2_palonnier_fourni","S2_fixations_m2"): continue
                for rs,ts in c.phases.values():
                    for i in np.linspace(0,len(ts)-1,12,dtype=int):
                        pont=detourer(pont,c.shapes[g].transform(np.c_[rs[i,g],ts[i,g]]))
        # Les poses témoins sont reprises du balayage complet précédent. Le STL
        # avec ces évidements est ensuite rebalyé indépendamment sur toutes les poses.
        g=next(g for g in c.geoms if c.names[g]=="stewart_link_rod/stewart_link_rod")
        rg=c.shapes[g]
        for ph,indices in {"descente":(120,320,442,483,515),"repos":(0,44,90),"reveil":(2,6,36,201)}.items():
            rs,ts=c.phases[ph]
            for i in indices:
                pont=detourer(pont,rg.transform(np.c_[rs[i,g],ts[i,g]]))
        tout=union([*parties,pont])
        if len(tout.decompose())!=1: continue
        exporter(dossier/"contreplaque.stl",tout)
        relu=lire_stl(dossier/"contreplaque.stl")
        if len(relu.decompose())!=1: continue
        exporter(dossier/"nervures.stl",pont)
        rapport=dict(seuil_grille_mm=seuil,volume_nouveau_mm3=relu.volume(),
                     volumes_aux_ancrages_mm3=[abs((part^pont).volume()) for part in parties],
                     solides_apres_relecture=len(relu.decompose()),trajets_mm=[s.tolist() for s in segments])
        if carte is not None:
            rapport["jeu_carte_mm"]=relu.min_gap(carte,10.)
            rapport["languettes_detachees_ecartees_mm3"]=[s.volume() for s in eclats]
        (dossier/"nervures.json").write_text(json.dumps(rapport,indent=2),"utf8")
        return
    raise ValueError("Aucune liaison monobloc dans les couloirs explorés")


def affiner(c):
    shapes=carte_locale(c)
    body=union(shapes.values())
    cable=shapes["goobay"]+shapes["depart_usb"]
    def compact(shape,step):
        pts=occ_points(shape)
        _,idx=np.unique(np.rint(pts/step),axis=0,return_index=True)
        return pts[idx]
    pts=compact(body,4)
    usb=compact(cable,2.7)
    with np.load(OUT/"champs.npz") as f:
        terrain=f["tous"]
        champ_usb=np.minimum(f["s5"]-6.7,f["s4"]-6.55)
    cp=grille_solide(lire_stl(OUT/"contreplaque.stl"),terrain.shape)
    terrain=np.minimum(terrain,STEP*(ndimage.distance_transform_edt(~cp)-ndimage.distance_transform_edt(cp)))
    def sample(field,positions):
        return ndimage.map_coordinates(field,((positions-ORIGINE)/STEP).T,order=1,prefilter=False,mode="constant",cval=-18)
    def loss(gaps):
        return np.mean(np.maximum(-gaps,0)**2)+.18*max(-gaps.min(),0)**2
    choix=[]
    for _,p,q in lire("recherche.json")[:22]:
        r0=Rotation.from_quat(q)
        def form(x):
            return Rotation.from_rotvec(np.radians(x[3:]))*r0,np.array(p)+x[:3]
        def obj(x):
            rot,t=form(x)
            r=rot.as_matrix()
            return loss(sample(terrain,pts@r.T+t)-3.4)+loss(sample(champ_usb,usb@r.T+t)-1.2)
        res=optimize.minimize(obj,np.zeros(6),method="Powell",bounds=[(-7,7)]*3+[(-16,16)]*3,
                              options=dict(maxiter=14,xtol=.05,ftol=.001))
        rot,t=form(res.x)
        choix.append([float(res.fun),t.tolist(),rot.as_quat().tolist()])
    ecrire("affinage.json",sorted(choix))


def proches(c,fine=False):
    """Classer les implantations par leurs interférences CAO, puis balayer les meilleures."""
    formes=carte_locale(c)
    cadre=union(formes.values())
    exclus=precedent.CARTE|{"fiche_usb_servo","cadre_carte_essai","depart_usb","contreplaque_henge_servo"}
    obs=[g for g in c.geoms if c.names[g] not in exclus]
    cp=lire_stl(OUT/"contreplaque.stl")
    total=[]
    candidats=lire("affinage.json")
    if fine: candidats+=lire("surface.json")
    for i,(_,p,q) in enumerate(candidats):
        t=np.c_[Rotation.from_quat(q).as_matrix(),p]
        obj=cadre.transform(t)
        data={}
        for g in obs:
            rs,ts=c.phases["descente"]
            mobile=np.ptp(ts[:,g],axis=0).max()>.02 or np.ptp(rs[:,g],axis=0).max()>.001
            for frame in ([0,120,204,len(ts)-1] if mobile else [0]):
                o=c.shapes[g].transform(np.c_[rs[frame,g],ts[frame,g]])
                a,b=np.array(obj.bounding_box()),np.array(o.bounding_box())
                if np.any(np.maximum(a[:3]-b[3:],b[:3]-a[3:])>3): continue
                v=abs((obj^o).volume())
                if v>.001: data[c.names[g]]=max(data.get(c.names[g],0),v)
        data["contreplaque"]=abs((cp^obj).volume())
        total.append([sum(data.values()),i,p,q,data])
    ecrire("criblage-final.json" if fine else "criblage-cao.json",sorted(total))


def controle_nervures(c, apres_poche=False):
    dossier=OUT/"pontage-apres-poche" if apres_poche else OUT
    pont=lire_stl(dossier/"nervures.stl")
    exclus=precedent.CARTE|{"fiche_usb_servo","cadre_carte_essai","depart_usb","contreplaque_henge_servo"}
    obs=[g for g in c.geoms if c.names[g] not in exclus]
    rapport=c.measure(pont,obs,5.)
    (dossier/"jeux-nervures.json").write_text(json.dumps(rapport,indent=2),"utf8")
    print({k:{n:v["min_borne_mm"] for n,v in row.items()} for k,row in rapport.items()},flush=True)


def ajuster_surface(c):
    """Affiner à 0,8 mm dans le repère de la carte, devant les surfaces réellement occupées."""
    formes=carte_locale(c)
    modele=union(formes.values())
    origine=np.floor(np.array(modele.bounding_box())[:3])-12
    pas=.8
    dim=np.ceil((np.array(modele.bounding_box())[3:]+12-origine)/pas).astype(int)+1
    # Une tranche par couche, trous conservés. Comparaison signée jusque dans
    # l'épaisseur des prises, y compris si une pièce entre entre deux cordons.
    from PIL import Image,ImageDraw
    grid=np.zeros(dim,bool)
    for iz in range(dim[2]):
        im=Image.new("1",dim[:2].tolist())
        draw=ImageDraw.Draw(im)
        polys=modele.slice(origine[2]+iz*pas).to_polygons()
        def aire(poly):
            return (poly[:,0]*np.roll(poly[:,1],-1)-poly[:,1]*np.roll(poly[:,0],-1)).sum()
        for poly in sorted(polys,key=lambda poly:-abs(aire(poly))):
            draw.polygon(list(map(tuple,np.rint((poly-origine[:2])/pas).astype(int))),fill=int(aire(poly)>0))
        grid[:,:,iz]=np.asarray(im).T
    signed=((ndimage.distance_transform_edt(~grid)-ndimage.distance_transform_edt(grid))*pas).astype("float32")
    dense=1.5
    # Un point par voxel occupé et par catégorie. Inclure les extrêmes de chaque phase.
    dims=(113,113,113)
    hard=np.zeros(dims,bool)
    modifiable=np.zeros_like(hard)
    def inserer(points,grille):
        ij=np.rint((points-ORIGINE)/dense).astype(int)
        ij=ij[((ij>=0)&(ij<dims)).all(1)]
        grille[tuple(ij.T)]=True
    exclus=precedent.CARTE|{"fiche_usb_servo","cadre_carte_essai","depart_usb","contreplaque_henge_servo"}
    for g in c.geoms:
        if c.names[g] in exclus: continue
        pts=precedent.nuage(c.shapes[g],1.3)
        if c.names[g].startswith(("mg90s","pi4","henge","hp_5w")):
            pts=np.vstack([pts,precedent.interieur(c.shapes[g])])
        for phase,(rs,ts) in c.phases.items():
            mobile=np.ptp(ts[:,g],0).max()>.01 or np.ptp(rs[:,g],0).max()>.0001
            for i in np.linspace(0,len(ts)-1,45 if mobile else 1,dtype=int):
                inserer(pts@rs[i,g].T+ts[i,g],hard)
    inserer(occ_points(lire_stl(OUT/"contreplaque.stl")),modifiable)
    a,b=[ORIGINE+np.argwhere(grille)*dense for grille in (hard,modifiable)]
    with np.load(OUT/"champs.npz") as f: ext=f["exterieur"]
    ext=STEP*(ndimage.distance_transform_edt(~ext)-ndimage.distance_transform_edt(ext))
    pts=precedent.nuage(modele,3.)
    def sample(field,positions,origin,scale,default):
        return ndimage.map_coordinates(field,((positions-origin)/scale).T,order=1,prefilter=False,mode="constant",cval=default)
    resultats=[]
    for spec in lire("criblage-cao.json")[:9]:
        _,ix,p,q,_=spec
        p=np.array(p)
        r0=Rotation.from_quat(q)
        a0=a[np.linalg.norm(a-p,axis=1)<59]
        b0=b[np.linalg.norm(b-p,axis=1)<59]
        def pose(x):
            return Rotation.from_rotvec(np.radians(x[3:]))*r0,p+x[:3]
        def peine(v,pond):
            bad=np.maximum(0,pond-v)
            return .09*bad.max()**2+20*np.mean(bad**2)
        x=np.zeros(6)
        for _ in range(4):
            r,t=pose(x)
            def actifs(cloud):
                d=sample(signed,(cloud-t)@r.as_matrix(),origine,pas,12)
                return cloud[d<7.5]
            aa,bb=actifs(a0),actifs(b0)
            def obj(x):
                r,t=pose(x)
                mat=r.as_matrix()
                da=sample(signed,(aa-t)@mat,origine,pas,12)
                db=sample(signed,(bb-t)@mat,origine,pas,12) if len(bb) else np.array([12.])
                de=sample(ext,pts@mat.T+t,ORIGINE,STEP,-20)
                return peine(da,3.8)+.3*peine(db,2)+.55*peine(de,2)
            res=optimize.minimize(obj,x,method="Powell",bounds=[(v-2.5,v+2.5) for v in x[:3]]+
                                  [(v-4,v+4) for v in x[3:]],options=dict(maxiter=7,xtol=.06,ftol=.002))
            x=res.x
        r,t=pose(x)
        resultats.append([float(res.fun),t.tolist(),r.as_quat().tolist()])
    ecrire("surface.json",resultats)


def montage_choisi():
    essais=lire("criblage-final.json")
    # La découpe de la contre-plaque est autorisée ; minimiser en priorité
    # les contacts avec les pièces qui doivent conserver leur géométrie.
    return min(essais,key=lambda s:s[0]-s[-1]["contreplaque"])


def qualifier(c):
    _,_,p,q,_=montage_choisi()
    t=np.c_[Rotation.from_quat(q).as_matrix(),p]
    exclus=precedent.CARTE|{"fiche_usb_servo","cadre_carte_essai","depart_usb","contreplaque_henge_servo"}
    obs=[g for g in c.geoms if c.names[g] not in exclus]
    formes=carte_locale(c)
    for k,obj in formes.items():
        seuil=7.1 if k in ("goobay","depart_usb") else 3.2
        rapport=c.measure(obj.transform(t),obs,seuil)
        ecrire("carte-"+k+".json",rapport)
    ensemble=union(formes.values()).transform(t)
    branches=[g for g in c.geoms if c.m.body(c.m.geom_bodyid[g]).name.endswith(("_3","_4"))
              and c.m.body(c.m.geom_bodyid[g]).name.startswith(("dc15","stewart_link"))]
    ecrire("jeux-S3-S4.json",c.measure(ensemble,branches,10.))
    hp=fixe(c,"hp_5w_gabarit")+fixe(c,"bague_hp_essai")
    ecrire("jeux-fixes.json",dict(carte_entiere_vers_hp_mm=ensemble.min_gap(hp,30.),
             carte_entiere_vers_dht_mm=ensemble.min_gap(fixe(c,"fil_option_dht22"),30.),
             fiche_et_depart_vers_dht_mm=(formes["goobay"]+formes["depart_usb"]).transform(t).min_gap(fixe(c,"fil_option_dht22"),30.)))


def temoins(c):
    """Isoler le circuit nu et vérifier les servos fixes et les bras S3 et S4."""
    _,_,p,q,_=montage_choisi()
    t=np.c_[Rotation.from_quat(q).as_matrix(),p]
    circuit=precedent.boite([-31,-21,0],[31,21,1.6])
    for x,y in precedent.TROUS:
        circuit-=precedent.cyl(x,y,1.35,-1,3)
    obstacles=[g for g in c.geoms if c.names[g].endswith(("head_front_3dprint","body_top_3dprint"))
               or c.names[g]=="mg90s_stewart_2"]
    ecrire("circuit-nu.json",c.measure(circuit.transform(t),obstacles,6))
    equipe=union(carte_locale(c).values()).transform(t)
    for i in (3,4):
        branches=[g for g in c.geoms if c.names[g]==f"mg90s_stewart_{i}" or
                  c.m.body(c.m.geom_bodyid[g]).name in (f"dc15_a01_horn_dummy_{i}",f"stewart_link_rod_{i}")]
        if len(branches)<3: raise ValueError(f"Géométries absentes sur S{i}")
        mesures=c.measure(equipe,branches,30)
        ecrire(f"branche-S{i}.json",mesures)


def assembler(c):
    _,_,p,q,_=montage_choisi()
    pivot,r0=repere("servo")
    r=Rotation.from_quat(q).as_matrix()
    x=[*(np.array(p)-pivot),*Rotation.from_matrix(r@r0.T).as_euler("xyz",degrees=True)]
    for f in ("hp.json","orientation-logement.json","platine_henge_servo-poche-essai.stl"):
        shutil.copyfile(REF/f,OUT/f)
    cp=lire_stl(OUT/"contreplaque.stl")
    shapes=carte_locale(c)
    t=np.c_[r,p]
    env=union(shapes.values()).transform(t)
    # Essayer de ménager un dégagement dans la pièce reliée. Le cadre relève
    # d'une vérification de montage distincte ; ceci est un essai d'encombrement.
    cutter=union(o.hull().minkowski_sum(M.sphere(1.3,12)).transform(t)
                 for v in shapes.values() for o in v.decompose() if o.volume()>.01)
    essai=cp-cutter
    morceaux=sorted(essai.decompose(),key=lambda m:-m.volume())
    volumes=[m.volume() for m in morceaux if m.volume()>.01]
    valide=len(volumes)==1
    final=morceaux[0] if valide else cp
    pontage=OUT/"pontage-apres-poche"/"contreplaque.stl"
    if pontage.exists():
        final=lire_stl(pontage)
        valide=len(final.decompose())==1 and final.min_gap(env,10.)>=3.
        if not valide: raise ValueError("Échec du passage de la carte après pontage")
    exporter(OUT/"contreplaque_henge_servo-poche-essai.stl",final)
    relu=lire_stl(OUT/"contreplaque_henge_servo-poche-essai.stl")
    if len(relu.decompose())!=1: raise ValueError("Échec du contrôle monobloc")
    ecrire("decoupe-platines.json",dict(monobloc=lire("nervures.json"),essai_passage_carte_mm3=volumes,
                passage_retenu=valide,volume_fini_mm3=relu.volume(),interference_carte_mm3=abs((env^relu).volume())))
    ecrire("carte.json",x)
    precedent.SORTIE=OUT
    precedent.scene_essai(precedent.charge(),x)


def archiver():
    """Conserver les témoins et le STL d'étude en dehors du paquet d'impression."""
    dest=Path(__file__).parent/"lot-six"
    pieces=OUT/"pontage-apres-poche"
    modele=pieces/"contreplaque.stl"
    if modele.read_bytes()!=(OUT/"contreplaque_henge_servo-poche-essai.stl").read_bytes():
        # Le STL de scène est réexporté lors de l'assemblage.
        a,b=lire_stl(modele),lire_stl(OUT/"contreplaque_henge_servo-poche-essai.stl")
        if abs(a.volume()-b.volume())>.01 or (a-b).volume()>.01 or (b-a).volume()>.01:
            raise RuntimeError("Le cycle a utilisé une autre contre-plaque")
    _,_,p,q,_=montage_choisi()
    reception=lire("reception.json")
    rapport={"statut":"étude rejetée pour montage et achat du lot",
             "centre_servo_mm":p,"quaternion_xyzw":q,"cycle":lire("cycle-essai.json"),
             "contreplaque":json.loads((pieces/"nervures.json").read_bytes()),
             "nervures_apres_poche":json.loads((pieces/"jeux-nervures.json").read_bytes()),
             "jeux_fixes":lire("jeux-fixes.json"),"circuit_nu":lire("circuit-nu.json"),
             "branches_carte_seuil_30_mm":{k:lire(f"branche-{k}.json") for k in ("S3","S4")},
             "bornes":"Un tableau vide indique que le seuil n'a pas été franchi à la tolérance de 0,03 mm près.",
             "goobay_et_depart_usb_seuil_12_mm":reception["goobay_et_depart_usb"],
             "makermind_et_bague":reception["makermind_et_bague"],
             "fil_dht22_vers_mecanisme":reception["fil_dht22_vers_mecanisme"],
             "intersections_observees_mm3":{}}
    for f in sorted(OUT.glob("carte-*.json")):
        rows=json.loads(f.read_bytes())
        rapport["intersections_observees_mm3"][f.stem]={
            phase:{nom:v["intersection_observee_mm3"] for nom,v in row.items() if v["intersection_observee_mm3"]>.0001}
            for phase,row in rows.items()}
    shutil.copyfile(modele,dest/"contreplaque-monobloc-essai.stl")
    (dest/"mesures-monobloc.json").write_text(json.dumps(rapport,ensure_ascii=False,indent=2)+"\n","utf8")


def chercher(c):
    with np.load(OUT/"champs.npz") as f:
        terrain=f["tous"]
        champ_usb=np.minimum(f["s5"]-6.7,f["s4"]-6.55)
    if (OUT/"contreplaque.stl").exists():
        extra=grille_solide(lire_stl(OUT/"contreplaque.stl"),terrain.shape)
        terrain=np.minimum(terrain,STEP*(ndimage.distance_transform_edt(~extra)-ndimage.distance_transform_edt(extra)))
    formes=carte_locale(c)
    pcb=union(formes.values())
    usb=formes["goobay"]+formes["depart_usb"]
    points=occ_points(pcb)
    cordon=occ_points(usb)
    # L'erreur de superposition sur grille est éliminée lors du contrôle des maillages.
    # Deux coûts : toute la carte dans le corps et exigences plus fortes près de l'USB.
    cout=np.maximum(0,4-terrain).clip(0,24).astype("float32")**2
    cu=np.maximum(0,1.25-champ_usb).clip(0,20).astype("float32")**2
    xyz=np.moveaxis(np.indices(cout.shape),0,-1)*STEP+ORIGINE
    autorise=(np.linalg.norm(xyz[:,:,:,:2],axis=3)<66)&(xyz[:,:,:,2]>=12)&(xyz[:,:,:,2]<=123)
    # Un point en dehors du volume doit être pénalisé même au-delà de la grille.
    def corr(cout,kernel,dehors):
        return signal.correlate(cout-dehors,kernel,mode="same",method="fft")+dehors*kernel.sum()
    def kernel(pts,r):
        ij=np.unique(np.rint(pts@r.T/STEP).astype(int),axis=0)
        a=np.abs(ij).max(0)
        k=np.zeros(2*a+1,dtype="float32")
        k[tuple((ij+a).T)]=1
        return k
    meilleurs={}
    for incl in (0,30,60,90,120,150,180):
        for az in (range(0,360,40) if incl not in (0,180) else (0,)):
            for spin in range(0,360,45):
                rot=Rotation.from_euler("ZYZ",[az,incl,spin],degrees=True)
                r=rot.as_matrix()
                kb,ku=kernel(points[::3],r),kernel(cordon[::2],r)
                scores=corr(cout,kb,300)/kb.sum()+.65*corr(cu,ku,16)/ku.sum()
                scores[~autorise]=np.inf
                for _ in range(4):
                    ij=np.array(np.unravel_index(scores.argmin(),scores.shape))
                    position=ORIGINE+STEP*ij
                    bucket=tuple(np.floor(position/15).astype(int))
                    s=float(scores[tuple(ij)])
                    if bucket not in meilleurs or s<meilleurs[bucket][0]:
                        meilleurs[bucket]=(s,position.tolist(),rot.as_quat().tolist())
                    scores[tuple(slice(max(0,i-5),i+6) for i in ij)]=np.inf
    tries=sorted(meilleurs.values())
    ecrire("recherche.json",tries)
    print(tries[:3],flush=True)


def main(mode):
    OUT.mkdir(exist_ok=True)
    if mode=="archiver":
        archiver()
        return
    c=charger()
    if mode=="champs": champs(c)
    elif mode=="relier": relier(c)
    elif mode=="relier-poche": relier(c,True)
    elif mode=="relier-poche-s2": relier(c,True,True)
    elif mode=="affiner": affiner(c)
    elif mode=="proches": proches(c)
    elif mode=="controle-nervures": controle_nervures(c)
    elif mode=="controle-pontage": controle_nervures(c,True)
    elif mode=="surface": ajuster_surface(c)
    elif mode=="classer": proches(c,True)
    elif mode=="cycle": assembler(c)
    elif mode=="qualifier": qualifier(c)
    elif mode=="temoins": temoins(c)
    elif mode=="chercher": chercher(c)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode")
    main(cli.parse_args().mode)
