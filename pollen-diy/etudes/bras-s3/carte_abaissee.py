"""Essais de montage abaissé, dans le repère du corps (mm)."""
import argparse
import json
import shutil
from pathlib import Path
from functools import lru_cache

import numpy as np
from scipy import ndimage, optimize
from scipy.spatial.transform import Rotation
from scipy import sparse
from itertools import product

import platine_monobloc as mono
from platine_monobloc import M, precedent, union

REF = mono.OUT
OUT = REF.parent / "carte-abaissee"
RAPPORT = Path(__file__).parent / "lot-six"
ORIGINE = np.array([-48., -10., 17.])
DIM = (140, 108, 146)
EXCLUS = precedent.CARTE | {"contreplaque_henge_servo", "fiche_usb_servo", "depart_usb", "cadre_carte_essai"}


def enregistrer(nom, valeur):
    (OUT/nom).write_text(json.dumps(valeur, indent=2, ensure_ascii=False)+"\n", "utf8")


def lire(nom):
    return json.loads((OUT/nom).read_bytes())


def scene():
    with np.load(REF/"cycle-essai.npz") as poses:
        return mono.Cycle(REF, poses)


def grille(c):
    occup = np.zeros(DIM, bool)
    groupes = {k:np.zeros_like(occup) for k in ("S3","S4","HP","S2-tete")}
    for g in c.geoms:
        nom = c.names[g]
        if nom in EXCLUS:
            continue
        forme = c.shapes[g]
        pts = precedent.nuage(forme, .75)
        if "3dprint" not in nom:
            pts = np.vstack([pts, precedent.interieur(forme)])
        piece = c.m.body(c.m.geom_bodyid[g]).name
        groupe = next((f"S{i}" for i in (3,4) if piece in
                       (f"dc15_a01_horn_dummy_{i}",f"stewart_link_rod_{i}") or nom == f"mg90s_stewart_{i}"), None)
        if nom in ("hp_5w_gabarit","bague_hp_essai"):
            groupe = "HP"
        if (nom=="mg90s_stewart_2" or nom.endswith(("head_front_3dprint","head_back_3dprint")) or
                piece in ("dc15_a01_horn_dummy_2","stewart_link_rod_2")):
            groupe = "S2-tete"
        for rs,ts in c.phases.values():
            mobile = np.ptp(ts[:,g],0).max()>.01 or np.ptp(rs[:,g],0).max()>.0001
            frames = np.unique(np.linspace(0,len(ts)-1,37,dtype=int)) if mobile else [0]
            for i in frames:
                indices = np.rint(pts @ rs[i,g].T + ts[i,g] - ORIGINE).astype(int)
                indices = indices[((indices>=0)&(indices<DIM)).all(1)]
                occup[tuple(indices.T)] = True
                if groupe:
                    groupes[groupe][tuple(indices.T)] = True
            if not mobile:
                break
    with np.load(REF/"champs.npz") as f:
        ext = f["exterieur"]
    coords = np.indices(DIM)+ORIGINE[:,None,None,None]
    ext = ndimage.map_coordinates(ext.astype(float),(coords-mono.ORIGINE[:,None,None,None])/mono.STEP,
                                   order=1, mode="constant", cval=1)>.55
    occup |= ext
    def signe(mask):
        mask |= ndimage.binary_closing(mask, iterations=1)
        return (ndimage.distance_transform_edt(~mask)-ndimage.distance_transform_edt(mask)).astype("float32")
    field = signe(occup)
    np.save(OUT/"obstacles.npy",field)
    np.save(OUT/"s2-tete.npy",signe(groupes["S2-tete"]))
    for k,target in (("S3",23.606),("S4",29.97),("HP",12.418)):
        field = np.minimum(field, signe(groupes[k])-(target-3))
    np.save(OUT/"champ.npy",field)


@lru_cache(maxsize=1)
def carte_reference(c):
    return mono.carte_locale(c)


def materiel(c, canaux, sens, courbe=0):
    formes = carte_reference(c).copy()
    p,r = mono.repere("servo")
    inv = np.c_[r.T,-r.T@p]
    plug, fil = precedent.goobay(sens)
    formes["goobay"], formes["depart_usb"] = plug.transform(inv),fil.transform(inv)
    centres = [x+(n-2.5)*2.54 for x,choix in zip((-17.4,0,17.4),canaux) for n in choix]
    formes["fiches_jr"] = union(precedent.boite([x-1.35,13,2.54],[x+1.35,21.2,16.64]) for x in centres)
    formes["sortie_fils_jr"] = union(precedent.boite([x-1.5,12.5,16.64],[x+1.5,22,25]) for x in centres)
    if courbe:
        # La section de réservation du faisceau suit un arc tangent à la sortie.
        # Les 2 premiers mm restent dans l'axe du boîtier JR.
        ray=12.
        plis=[]
        for x in centres:
            section=precedent.boite([x-1.5,-4.75,-.10],[x+1.5,4.75,.10])
            tranches=[]
            for a in np.linspace(0,6.36/ray,9):
                angle=np.sign(courbe)*a
                rot=Rotation.from_rotvec([-angle,0,0]).as_matrix()
                centre=[0,17.25+np.sign(courbe)*ray*(1-np.cos(a)),18.64+ray*np.sin(a)]
                tranches.append(section.transform(np.c_[rot,centre]))
            plis.append(precedent.boite([x-1.5,12.5,16.64],[x+1.5,22.,18.64]))
            plis.extend(M.batch_hull([a,b]) for a,b in zip(tranches,tranches[1:]))
        formes["sortie_fils_jr"]=union(plis)
    return formes


def depart():
    ancienne = json.loads((RAPPORT/"mesures-monobloc.json").read_bytes())
    return np.array(ancienne["centre_servo_mm"]),Rotation.from_quat(ancienne["quaternion_xyzw"])


def descentes_droites(c):
    p,r = depart()
    formes = materiel(c,[(0,2,4)]*3,-1)
    obstacles = {"servo_S2": mono.fixe(c,"mg90s_stewart_2"),"tete_au_repos": mono.fixe(c,"xl_330/head_front_3dprint")}
    rapport = []
    for dz in (0,-2,-4,-6,-10,-15,-22):
        transformation=np.c_[r.as_matrix(),p+[0,0,dz]]
        mesures={}
        for n in ("servo2040_cablee","fiches_jr"):
            objet=formes[n].transform(transformation)
            mesures[n]={k:{"jeu_mm":objet.min_gap(o,35),"intersection_mm3":abs((objet^o).volume())}
                        for k,o in obstacles.items()}
        rapport.append(dict(dz_mm=dz,mesures=mesures))
    enregistrer("descentes-verticales.json",rapport)


def chercher(c):
    field = np.load(OUT/"champ.npy")
    p0,r0 = depart()
    variantes = []
    for sens in (-1,1):
        for rang in ((0,2,4),(1,3,5),(0,3,5)):
            canaux = [rang]*3
            formes = materiel(c,canaux,sens)
            pts = mono.occ_points(union(formes.values()))
            def points(pas):
                _,idx = np.unique(np.rint(pts/pas),axis=0,return_index=True)
                return pts[idx]
            def cout(x,nuage):
                r = Rotation.from_rotvec(np.radians(x[3:]))*r0
                xyz = nuage @ r.as_matrix().T + p0+x[:3]-ORIGINE
                d = ndimage.map_coordinates(field,xyz.T,order=1,mode="constant",cval=-14,prefilter=False)
                manque = np.maximum(0,4.2-d)
                return manque.max()+.5*np.mean(np.sort(manque)[-max(1,len(d)//30):])
            bornes = [(-24,17),(-18,10),(-27,-1),(-62,62),(-65,65),(-85,85)]
            large = optimize.differential_evolution(cout,bornes,args=(points(5),),seed=47,
                            maxiter=43,popsize=7,tol=.005,polish=False)
            departs=[large.x, np.array([0,0,-4,0,0,0]),np.array([0,0,-8,0,0,0])]
            for x in departs:
                opt=optimize.minimize(cout,x,args=(points(2.4),),bounds=bornes,method="Powell",
                                      options=dict(maxiter=14,xtol=.04,ftol=.001))
                v=opt.x
                variantes.append(dict(cout=float(opt.fun),delta=v[:3].tolist(),q=(Rotation.from_rotvec(np.radians(v[3:]))*r0).as_quat().tolist(),
                                      canaux=canaux,sens=sens))
            enregistrer("variantes.json",sorted(variantes,key=lambda o:o["cout"]))


def classement(c, fichier=None):
    p0,_=depart()
    variantes=lire("variantes.json")
    if (OUT/"variantes-ciblees.json").exists(): variantes+=lire("variantes-ciblees.json")
    if fichier:
        variantes=lire(f"variantes-{fichier}.json")
    cache={}
    ensemble_obs={}
    for g in c.geoms:
        if c.names[g] in EXCLUS: continue
        rs,ts=c.phases["descente"]
        positions=[0,125,258,397,483,515] if np.ptp(ts[:,g],0).max()>.01 or np.ptp(rs[:,g],0).max()>.0001 else [0]
        ensemble_obs[g]=[c.shapes[g].transform(np.c_[rs[i,g],ts[i,g]]) for i in positions]
    classement=[]
    for variante in variantes:
        key=(tuple(map(tuple,variante["canaux"])),variante["sens"],variante.get("courbe",0))
        if key not in cache:
            cache[key]=materiel(c,*key)
        shapes=cache[key]
        t=np.c_[Rotation.from_quat(variante["q"]).as_matrix(),p0+variante["delta"]]
        equipe=union(shapes.values()).transform(t)
        bounds=np.array(equipe.bounding_box())
        pertes={}
        for g, poses in ensemble_obs.items():
            nom=c.names[g]
            seuil=3.15
            if nom in ("bague_hp_essai","hp_5w_gabarit"): seuil=12.418
            for i,minimum in ((3,23.606),(4,29.97)):
                if nom==f"mg90s_stewart_{i}" or c.m.body(c.m.geom_bodyid[g]).name in (f"dc15_a01_horn_dummy_{i}",f"stewart_link_rod_{i}"):
                    seuil=minimum
            for mobile in poses:
                bb=np.array(mobile.bounding_box())
                if np.any(np.maximum(bb[:3]-bounds[3:],bounds[:3]-bb[3:])>seuil): continue
                gap=equipe.min_gap(mobile,seuil)
                if gap>=seuil: continue
                volume=abs((equipe^mobile).volume()) if gap<.0001 else 0
                pertes[nom]=max(pertes.get(nom,0),seuil-gap+volume**(1/3))
        classement.append(dict(**variante,score=max(pertes.values(),default=0)+.10*sum(pertes.values()),obstacles=pertes))
    enregistrer(f"classement-{fichier}.json" if fichier else "classement.json",sorted(classement,key=lambda o:o["score"]))


def autres_flancs(c):
    p0,_=depart()
    candidats=json.loads((REF/"recherche.json").read_bytes())
    with np.load(REF/"champs.npz") as f: terrain=f["tous"]
    variantes=[]
    for sens,canaux,pli in ((1,[(1,3,5)]*3,-1),(-1,[(0,2,4)]*3,1)):
        nuage=mono.occ_points(union(materiel(c,canaux,sens,pli).values()))
        _,idx=np.unique(np.rint(nuage/3),axis=0,return_index=True)
        nuage=nuage[idx]
        for _,p,q in [s for s in candidats if 43<s[1][2]<=105 and np.linalg.norm(np.array(s[1])[:2]-p0[:2])>28][:7]:
            rot=Rotation.from_quat(q)
            def objectif(x):
                r=(Rotation.from_rotvec(np.radians(x[3:]))*rot).as_matrix()
                ij=((nuage@r.T + p+x[:3]-mono.ORIGINE)/mono.STEP).T
                d=ndimage.map_coordinates(terrain,ij,order=1,mode="constant",cval=-14,prefilter=False)
                return float(np.maximum(0,4.-d).max()+3*np.maximum(0,4.-d).mean())
            res=optimize.minimize(objectif,np.zeros(6),method="Powell",bounds=[(-7,7),(-7,7),(-9,min(5,108-p[2]))]+[(-20,20)]*3,
                                  options=dict(maxiter=10,xtol=.08,ftol=.002))
            v=res.x
            variantes.append(dict(cout=float(res.fun),delta=(p+v[:3]-p0).tolist(),
                                  q=(Rotation.from_rotvec(np.radians(v[3:]))*rot).as_quat().tolist(),
                                  sens=sens,canaux=canaux,courbe=pli))
    enregistrer("variantes-flancs.json",variantes)


def cibler(c, retourner=False):
    p0,r0=depart()
    total=np.load(OUT/"champ.npy")
    cible=np.load(OUT/"s2-tete.npy")
    variantes=[]
    sources=lire("variantes.json")
    for rang,sens,pli in (((0,2,4),-1,-1),((1,3,5),1,1),((0,3,5),-1,1),((0,2,5),1,-1)):
        base=r0
        if retourner:
            axe={ (0,2,4):"x",(1,3,5):"y",(0,3,5):"z",(0,2,5):"z"}[rang]
            base=r0*Rotation.from_euler(axe,180,degrees=True)
        canaux=[rang]*3
        forme=union(materiel(c,canaux,sens,pli).values())
        pts=mono.occ_points(forme)
        _,idx=np.unique(np.rint(pts/2.5),axis=0,return_index=True)
        pts=pts[idx]
        for priorite in (.4,1.5,5):
            def objectif(x):
                mat=(Rotation.from_rotvec(np.radians(x[3:]))*base).as_matrix()
                coords=(pts@mat.T+p0+x[:3]-ORIGINE).T
                def manque(field):
                    d=ndimage.map_coordinates(field,coords,order=1,mode="constant",cval=-14,prefilter=False)
                    return max(0,4.2-float(d.min()))+float(np.maximum(0,4.2-d).mean())
                return manque(total)+priorite*manque(cible)
            depart_opt=sources[0]
            angle=(Rotation.from_quat(depart_opt["q"])*r0.inv()).as_rotvec()
            x=np.r_[depart_opt["delta"],np.degrees(angle)]
            res=optimize.minimize(objectif,x,method="Powell",bounds=[(-24,17),(-18,10),(-27,-1)]+[(-85,85)]*3,
                                  options=dict(maxiter=16,xtol=.05,ftol=.001))
            v=res.x
            variantes.append(dict(cout=float(res.fun),delta=v[:3].tolist(),q=(Rotation.from_rotvec(np.radians(v[3:]))*base).as_quat().tolist(),
                                  canaux=canaux,sens=sens,courbe=pli,priorite=priorite))
    enregistrer("variantes-retournees.json" if retourner else "variantes-ciblees.json",variantes)


def montage(c, spec):
    p,_=depart()
    t=np.c_[Rotation.from_quat(spec["q"]).as_matrix(),p+spec["delta"]]
    return t,materiel(c,spec["canaux"],spec["sens"],spec.get("courbe",0))


def contreplaque(c, spec, reprendre=False):
    t,formes=montage(c,spec)
    carte=union(formes.values()).transform(t)
    reserve=union(o.hull().minkowski_sum(M.sphere(3.55,24)).transform(t)
                  for f in formes.values() for o in f.decompose() if o.volume()>.01)
    origine=mono.lire_stl(REF/"contreplaque.stl")
    if reprendre:
        # Conserver les renforts de la dernière pièce, puis soulager uniquement
        # leur matière ajoutée du côté de S2. Conserver les portées d'origine.
        ancienne=mono.lire_stl(REF/"pontage-apres-poche"/"contreplaque.stl")
        plat=ancienne-origine
        outil=mono.fixe(c,"mg90s_stewart_2").hull().minkowski_sum(M.sphere(3.55,24))
        for g in c.geoms:
            if c.names[g] not in ("S2_adaptateur","S2_palonnier_fourni","S2_fixations_m2"): continue
            for rs,ts in c.phases.values():
                for i in np.linspace(0,len(ts)-1,12,dtype=int):
                    outil+=c.shapes[g].hull().minkowski_sum(M.sphere(3.55,24)).transform(np.c_[rs[i,g],ts[i,g]])
        origine=ancienne-(plat^outil)
    coupe=origine-reserve
    blocs=sorted((o for o in coupe.decompose() if o.volume()>.01),key=lambda o:-o.volume())
    # Les éclats détachés de la poche sont documentés et exclus du candidat.
    principaux=[o for o in blocs if o.volume()>30]
    bilan=dict(volumes_apres_poche_mm3=[o.volume() for o in blocs],monobloc=False)
    field=np.load(OUT/"obstacles.npy")
    carte_pts=mono.occ_points(carte)
    indices=np.rint(carte_pts-ORIGINE).astype(int)
    indices=indices[((indices>=0)&(indices<DIM)).all(1)]
    occ=np.zeros(DIM,bool)
    occ[tuple(indices.T)]=True
    champ=np.minimum(field,ndimage.distance_transform_edt(~occ))[::2,::2,::2]
    origine_grille=ORIGINE
    pas=2.
    if reprendre:
        # Autoriser également un contournement par le flanc opposé dans la coque.
        with np.load(REF/"champs.npz") as grille:
            global_mm=grille["tous"].copy()
        pas=mono.STEP
        origine_grille=mono.ORIGINE
        coord=origine_grille[:,None,None,None]+pas*np.indices(global_mm.shape)
        loc=(coord-ORIGINE[:,None,None,None])/2.
        sous_grille=ndimage.map_coordinates(champ,loc,order=1,mode="constant",cval=100.)
        champ=np.minimum(global_mm,sous_grille)
    dim=np.array(champ.shape)
    plateau=mono.cables_existants((69,69,69))
    xyz=origine_grille[:,None,None,None]+pas*np.indices(champ.shape)
    ij=(xyz-mono.ORIGINE[:,None,None,None])/mono.STEP
    fil=ndimage.map_coordinates(ndimage.distance_transform_edt(~plateau)*mono.STEP,ij,order=1,mode="constant",cval=0)
    champ=np.minimum(champ,fil)
    for marge in (7.5,6.5,5.7,5.1,4.6,4.0,3.5,3.0):
        indexes=np.argwhere(champ>=marge)
        ids=np.full(dim,-1,int)
        ids[tuple(indexes.T)]=np.arange(len(indexes))
        lignes=[]; cols=[]; poids=[]
        for delta in product((-1,0,1),repeat=3):
            if delta<=(0,0,0): continue
            voisins=indexes+delta
            ok=((voisins>=0)&(voisins<dim)).all(1)
            a=np.flatnonzero(ok)
            b=ids[tuple(voisins[ok].T)]
            a,b=a[b>=0],b[b>=0]
            w=np.full(len(a),pas*np.linalg.norm(delta))
            lignes.extend((a,b)); cols.extend((b,a)); poids.extend((w,w))
        graph=sparse.csr_matrix((np.concatenate(poids),(np.concatenate(lignes),np.concatenate(cols))),shape=(len(indexes),len(indexes)))
        hits=[]
        for bloc in principaux:
            pts=mono.occ_points(bloc)
            idx=np.unique(np.rint((pts-origine_grille)/pas).astype(int),axis=0)
            idx=idx[((idx>=0)&(idx<dim)).all(1)]
            nodes=ids[tuple(idx.T)]
            hits.append(nodes[nodes>=0])
        bilan.setdefault("essais_nervure",[]).append(dict(seuil=marge,attaches_accessibles=[len(n) for n in hits]))
        if not all(len(nodes) for nodes in hits): continue
        lies=[0]; libres=set(range(1,len(principaux)))
        ponts=[]
        while libres:
            dist,prev,_=sparse.csgraph.dijkstra(graph,indices=np.unique(np.concatenate([hits[k] for k in lies])),
                            min_only=True,return_predecessors=True)
            k=min(libres,key=lambda i:dist[hits[i]].min())
            n=hits[k][dist[hits[k]].argmin()]
            if not np.isfinite(dist[n]): break
            chemin=[n]
            while prev[chemin[-1]]>=0: chemin.append(prev[chemin[-1]])
            pts=origine_grille+pas*indexes[chemin]
            ponts.extend(M.sphere(2.4,24).translate(p) for p in pts)
            ponts.extend(mono.tube(a,b,2.4) for a,b in zip(pts,pts[1:]))
            lies.append(k); libres.remove(k)
        if libres:
            bilan["essais_nervure"][-1]["ilots_inaccessibles"]=sorted(libres)
            continue
        neuf=union(ponts) if ponts else M()
        final=union([*principaux,neuf])
        composants=sorted(final.decompose(),key=lambda m:-m.volume())
        bilan["essais_nervure"][-1]["volumes_apres_union_mm3"]=[round(obj.volume(),6) for obj in composants]
        if sum(abs(obj.volume()) for obj in composants[1:])>.001: continue
        final=composants[0]
        fichier=OUT/("contreplaque-reprise.stl" if reprendre else "contreplaque_henge_servo-poche-essai.stl")
        mono.exporter(fichier,final.simplify(.01))
        relu=mono.lire_stl(fichier)
        for _ in range(3):
            morceaux=sorted(relu.decompose(),key=lambda m:-m.volume())
            if len(morceaux)==1 or sum(abs(m.volume()) for m in morceaux[1:])>.001: break
            mono.exporter(fichier,morceaux[0].simplify(.015))
            relu=mono.lire_stl(fichier)
        if len(relu.decompose())!=1: continue
        bilan.update(monobloc=True,jeu_carte_mm=relu.min_gap(carte,15),volume_mm3=relu.volume(),
                     seuil_grille_mm=marge,ancrages_mm3=[(o^neuf).volume() for o in principaux])
        if ponts:
            mono.exporter(OUT/"nervures.stl",neuf)
            obs=[g for g in c.geoms if c.names[g] not in EXCLUS]
            bilan["nervures"]=c.measure(neuf,obs,5.)
        break
    enregistrer("contreplaque-reprise.json" if reprendre else "contreplaque.json",bilan)
    return bilan


def rejouer(c, reprise=False):
    spec=lire("choix.json")
    t,local=montage(c,spec)
    if reprise:
        bilan=lire("contreplaque-reprise.json")
        if not bilan.get("monobloc"): raise ValueError("La reprise n'est pas monobloc")
        fichier=OUT/"contreplaque-reprise.stl"
        if (OUT/"soulagement.json").exists():
            degage=lire("soulagement.json")
            if degage["monobloc"] and degage["jeu_carte_mm"]>=3.205:
                bilan=degage
                fichier=OUT/"contreplaque-degagee.stl"
        shutil.copyfile(fichier,OUT/"contreplaque_henge_servo-poche-essai.stl")
        bilan["fichier_essai"]=fichier.name
    else:
        bilan=contreplaque(c,spec)
    if not bilan["monobloc"]:
        # Rejouer avec la dernière pièce réellement monobloc et enregistrer
        # explicitement son conflit éventuel avec la carte à sa nouvelle place.
        shutil.copyfile(REF/"contreplaque_henge_servo-poche-essai.stl",OUT/"contreplaque_henge_servo-poche-essai.stl")
        p=mono.lire_stl(OUT/"contreplaque_henge_servo-poche-essai.stl")
        bilan["ancienne_en_scene_intersection_mm3"]=abs((p^union(local.values()).transform(t)).volume())
    enregistrer("decoupe-platines.json",bilan)
    for n in ("platine_henge_servo-poche-essai.stl","hp.json","orientation-logement.json"):
        shutil.copyfile(REF/n,OUT/n)
    p,r=mono.repere("servo")
    ancienne=np.c_[r,p]
    avant={k:o.transform(ancienne) for k,o in local.items() if k!="cadre"}
    param=[*(t[:,3]-p),*Rotation.from_matrix(t[:,:3]@r.T).as_euler("xyz",degrees=True)]
    enregistrer("carte.json",param)
    precedent.SORTIE=OUT
    precedent.scene_essai(precedent.charge(),param,carte=avant)
    precedent.reception()


def soulager(c):
    """Évider les nervures près de la carte, du HP et de la biellette S2."""
    spec=lire("choix.json")
    t,formes=montage(c,spec)
    carte=union(formes.values()).transform(t)
    reserve=union(o.hull().minkowski_sum(M.sphere(3.55,24)).transform(t)
                  for f in formes.values() for o in f.decompose() if o.volume()>.01)
    plaque=mono.lire_stl(OUT/"contreplaque-reprise.stl")
    nervures=mono.lire_stl(OUT/"nervures.stl")
    blocs=[s for s in nervures.decompose() if s.volume()>.001]
    sphere=M.sphere(3.64,24)
    danger=[reserve]
    def reserver(geom):
        for b in blocs:
            lim=np.asarray(b.bounding_box())
            box=precedent.boite(lim[:3]-5,lim[3:]+5)
            for o in (geom^box).decompose():
                if o.volume()>.001:
                    danger.append(o.hull().minkowski_sum(sphere))
    for nom in ("bague_hp_essai","body_down_3dprint/body_top_3dprint"):
        reserver(mono.fixe(c,nom))
    g=next(g for g in c.geoms if c.names[g].startswith("stewart_link_rod_2/"))
    for phase,(rs,ts) in c.phases.items():
        indices=list(np.linspace(0,len(ts)-1,16,dtype=int))
        if phase=="descente":
            # Minimum trouvé par balayage de la première nervure, entre deux
            # poses régulières de dimensionnement du dégagement.
            indices+=list(range(113,140,3))
        for i in indices:
            reserver(c.shapes[g].transform(np.c_[rs[i,g],ts[i,g]]))
    outil=union(danger)
    nouvelle=(plaque-((nervures^outil)+reserve)).simplify(.01)
    parties=sorted(nouvelle.decompose(),key=lambda m:-m.volume())
    bilan={"volumes_mm3":[o.volume() for o in parties],"monobloc":False}
    if sum(abs(o.volume()) for o in parties[1:])<.001:
        fichier=OUT/"contreplaque-degagee.stl"
        mono.exporter(fichier,parties[0])
        propre=mono.lire_stl(fichier)
        morceaux=sorted(propre.decompose(),key=lambda o:-o.volume())
        if sum(abs(o.volume()) for o in morceaux[1:])<.001:
            mono.exporter(fichier,morceaux[0].simplify(.015))
            propre=mono.lire_stl(fichier)
        if len(propre.decompose())==1:
            bilan.update(monobloc=True,jeu_carte_mm=propre.min_gap(carte,15),volume_mm3=propre.volume())
            obs=[g for g in c.geoms if c.names[g] not in EXCLUS]
            bilan["nervures"]=c.measure(nervures-outil,obs,5.)
    enregistrer("soulagement.json",bilan)


def verifier_equipement(c):
    spec=lire("choix.json")
    t,formes=montage(c,spec)
    obstacles=[g for g in c.geoms if c.names[g] not in EXCLUS]
    mesures={}
    ensemble=union(formes.values()).transform(t)
    for i in (2,3,4):
        branches=[g for g in obstacles if c.names[g]==f"mg90s_stewart_{i}" or
                  c.m.body(c.m.geom_bodyid[g]).name in (f"dc15_a01_horn_dummy_{i}",f"stewart_link_rod_{i}")]
        mesures[f"branche_S{i}"]=c.measure(ensemble,branches,30.)
    mesures["vers_MakerMind_et_bague_mm"]=ensemble.min_gap(mono.fixe(c,"hp_5w_gabarit")+mono.fixe(c,"bague_hp_essai"),32.)
    mesures["tete"]=c.measure(ensemble,[g for g in obstacles if c.names[g].endswith(("head_front_3dprint","head_back_3dprint"))],16)
    for k,obj in formes.items():
        mesures[k]=c.measure(obj.transform(t),obstacles,3.10)
    enregistrer("equipement.json",mesures)


def circuit_nu(c):
    t,_=montage(c,lire("choix.json"))
    carte=precedent.boite([-31,-21,0],[31,21,1.6])
    for x,y in precedent.TROUS:
        carte-=precedent.cyl(x,y,1.35,-1,3)
    obstacles=[g for g in c.geoms if c.names[g] not in EXCLUS]
    enregistrer("circuit-nu.json",c.measure(carte.transform(t),obstacles,3.2))


def coupe_collision(c):
    """Coupe CAO dans le plan médian du PCB à la pose de collision S1."""
    from PIL import Image, ImageDraw, ImageFont
    phase="descente"
    i=lire("circuit-nu.json")[phase]["S1_adaptateur"]["pose"]
    t,_=montage(c,lire("choix.json"))
    inv=np.c_[t[:,:3].T,-t[:,:3].T@t[:,3]]
    im=Image.new("RGB",(960,690),"#fafafa")
    dessin=ImageDraw.Draw(im)
    def police_coupe(taille):
        for famille in ("DejaVuSans.ttf","arial.ttf"):
            try: return ImageFont.truetype(famille,taille)
            except OSError: continue
        return ImageFont.load_default(size=taille)
    titre=police_coupe(29)
    police=police_coupe(21)
    dessin.text((35,22),"Interférence de la carte avec S1",font=titre,fill="#192d3a")
    dessin.text((35,70),"Coupe à mi-épaisseur du circuit de 1,6 mm pendant la descente",font=police,fill="#334955")
    def proj(poly):
        return [(round(480+11*x),round(367-11*y)) for x,y in poly]
    circuit=precedent.boite([-31,-21,0],[31,21,1.6])
    for x,y in precedent.TROUS: circuit-=precedent.cyl(x,y,1.35,-1,3)
    def poser(piece,color):
        mask=Image.new("1",im.size,0)
        draw=ImageDraw.Draw(mask)
        contours=piece.slice(.8).to_polygons()
        def aire(poly): return np.sum(poly[:,0]*np.roll(poly[:,1],-1)-poly[:,1]*np.roll(poly[:,0],-1))
        for poly in sorted(contours,key=lambda p:-abs(aire(p))):
            draw.polygon(proj(poly),fill=1 if aire(poly)>0 else 0)
        im.paste(color,(0,0,*im.size),mask)
    poser(circuit,"#9ccfc5")
    rs,ts=c.phases[phase]
    g=next(g for g in c.geoms if c.names[g]=="S1_adaptateur")
    s1=c.shapes[g].transform(np.c_[rs[i,g],ts[i,g]]).transform(inv)
    poser(s1,"#e8ab57")
    poser(circuit^s1,"#a52428")
    for x,col,leg in ((55,"#9ccfc5","Circuit Servo 2040"),(355,"#e8ab57","Adaptateur S1"),(639,"#a52428","Matière en commun")):
        dessin.rectangle((x,626,x+24,650),fill=col)
        dessin.text((x+33,624),leg,font=police,fill="#192d3a")
    im.save(RAPPORT/"coupe-carte-abaissee.png")


def archiver():
    classements=lire("classement.json")
    retour=OUT/"classement-retournees.json"
    classements+=json.loads((retour if retour.exists() else OUT/"classement-retourne.json").read_bytes())
    classements+=lire("classement-flancs.json")
    equip=lire("equipement.json")
    reception=lire("reception.json")
    choix=lire("choix.json")
    art={
        "conclusion":"Implantation d'étude. Le circuit nu rencontre la coque et la branche S1.",
        "montage":choix,"centre_mm":(depart()[0]+choix["delta"]).tolist(),
        "recherche":{"variantes_controlees":len(classements),
            "nombre_sans_deficit_aux_poses_temoin":sum(not row["obstacles"] for row in classements),
            "descente_verticale":lire("descentes-verticales.json"),
            "essais":[{"delta_mm":v["delta"],"quaternion_xyzw":v["q"],"canaux":v["canaux"],
                       "sens_usb":v["sens"],"direction_sortie_jr":v.get("courbe",0),
                       "deficits_score":v["obstacles"]} for v in classements]},
        "cycle":lire("cycle-essai.json"),"controle_stl":equip,
        "circuit_nu":lire("circuit-nu.json"),"contreplaque_en_scene":lire("decoupe-platines.json"),
        "contreplaque_reprise":lire("contreplaque-reprise.json"),"soulagement":lire("soulagement.json"),
        "DHT22":reception["fil_dht22_vers_mecanisme"],"MakerMind":reception["makermind_et_bague"],
        "Goobay":reception["goobay_et_depart_usb"]}
    (RAPPORT/"mesures-carte-abaissee.json").write_text(json.dumps(art,indent=2,ensure_ascii=False)+"\n","utf8")
    plaque=OUT/"contreplaque_henge_servo-poche-essai.stl"
    if art["contreplaque_en_scene"].get("monobloc"):
        if len(mono.lire_stl(plaque).decompose())!=1: raise ValueError("Le STL de la scène est disjoint")
        shutil.copyfile(plaque,RAPPORT/"contreplaque-abaissee-etude.stl")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("grille","chercher","verticale","classer","cibler","retourner","classer-retours","rejouer","verifier","reprendre-plaque","circuit-nu","flancs","classer-flancs","coupe","archiver","choisir","rejouer-reprise","soulager"))
    mode=parser.parse_args().mode
    OUT.mkdir(exist_ok=True)
    if mode=="archiver":
        archiver()
        raise SystemExit(0)
    if mode=="choisir":
        # Le témoin privilégie les deux dégagements demandés sur le flanc initial.
        essais=lire("variantes-ciblees.json")
        spec=next(s for s in essais if s["sens"]==-1 and s["courbe"]==-1 and s["priorite"]==5)
        enregistrer("choix.json",spec)
        raise SystemExit(0)
    {"grille":grille,"chercher":chercher,"verticale":descentes_droites,"classer":classement,"cibler":cibler,
     "retourner":lambda c:cibler(c,True),"classer-retours":lambda c:classement(c,"retournees"),
     "flancs":autres_flancs,"classer-flancs":lambda c:classement(c,"flancs"),
     "reprendre-plaque":lambda c:contreplaque(c,lire("choix.json"),True),
     "rejouer":rejouer,"rejouer-reprise":lambda c:rejouer(c,True),"verifier":verifier_equipement,
     "circuit-nu":circuit_nu,"coupe":coupe_collision,"soulager":soulager}[mode](scene())
