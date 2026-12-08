"""Coque +9 mm, recherche conjointe avec le GPIO et les deux équipements fixes."""
import json
import sys
from itertools import combinations

import numpy as np
from scipy import ndimage, optimize
from scipy.spatial.transform import Rotation

import fil_huit_mm as fil
import implantation_huit_mm as huit
from inclinaison_centrale import bas, cycle, equipement, fils, matrice, recherche

OUT = recherche.OUT / "hp-fixe-9-mm"
ETUDE = fil.ETUDE
DZ = np.array([0., 0., 1.])
BASE = "pi-dessous"
CONVERTISSEURS = ("henge-axial", "henge-avant", "henge-arriere")
PHASES = ("descente", "repos", "reveil")


def lire(p):
    return json.loads(p.read_bytes())


def configuration():
    plan = lire(ETUDE / "fil-dht22-8mm.json")
    points = np.array(plan["points_avec_extremites_mm"]) + DZ
    plan.update(points_avec_extremites_mm=points.tolist(), repere="Monde au neutre, rehausse totale +9 mm")
    c = bas.charger(bas.SOURCE)
    fixes = []
    for nom in ("servo", "makermind"):
        p = dict(plan["implantation"][nom])
        p["t"] = (np.array(p["t"]) + DZ).tolist()
        fixes.append((nom, p, huit.sept.objet(c, nom).transform(matrice(p))))
    return c, plan, points, fixes


def champ_obstacles(objets):
    mask = np.zeros(recherche.DIM, bool)
    for objet in objets:
        pts = recherche.nuage(objet)
        idx = np.rint((pts-recherche.ORIG)/recherche.PAS).astype(int)
        idx = idx[((idx>=0)&(idx<recherche.DIM)).all(1)]
        mask[tuple(idx.T)] = True
    return (ndimage.distance_transform_edt(~mask)-ndimage.distance_transform_edt(mask))*recherche.PAS


def chercher(tous_carters=False):
    source, plan, points, fixes = configuration()
    c = bas.charger(recherche.OUT/"cycle-9")
    complet = fil.cordon(points, fil.RAYON)
    ecran = [solide for _, _, solide in fixes]
    obstacles = {i:bas.fixe(c, f"mg90s_stewart_{i}") for i in range(1,7)}
    with np.load(huit.OUT/"champs.npz") as grid:
        # Amorces seulement. Les positions et le bord sont recontrôlés sur les solides à +9 mm.
        general = ndimage.shift(grid["tout"], (0,0,.5), order=1, cval=-24.)
        bord = ndimage.shift(grid["bord"], (0,0,.5), order=1, cval=-24.)
    coques = [bas.fixe(c,n) for n in (bas.COQUE,bas.etude.ref.COQUE,"body_foot_3dprint/body_foot_3dprint")]
    rng = np.random.default_rng(20261209)
    precedent = plan["implantation"][BASE]
    rot8 = Rotation.from_quat(precedent["q"])
    gpio = rot8.inv().apply(points[0] - DZ - np.array(precedent["t"]))
    retenues = {}
    if tous_carters:
        poses=lire(OUT/"choix.json")
        ecran.append(equipement(source,BASE).transform(matrice(poses[BASE])))
        trajet=lire(OUT/"fil-dht22.json")
        complet=fil.cordon(np.array(trajet["points_avec_extremites_mm"]),fil.RAYON)
    for nom in (BASE, *CONVERTISSEURS):
        pi = nom == BASE
        if tous_carters and pi:
            continue
        cible = list(obstacles.values()) if tous_carters else [obstacles[i] for i in ((1,2) if pi else (3,4))]
        rigides = [*ecran, *cible]
        if not pi:
            rigides.append(complet)
        obj = equipement(source,nom)
        pts = huit.sept.points(obj)
        centre = np.mean(np.reshape(obj.bounding_box(), (2,3)), 0)
        critique = champ_obstacles(rigides)
        sondes = pts[rng.choice(len(pts),min(380,len(pts)),replace=False)]

        def evaluer(r,t,nuage):
            ids = ((r.apply(nuage)+t-recherche.ORIG)/recherche.PAS).T
            pertes = []
            for champ in (critique, bord, general):
                valeurs = ndimage.map_coordinates(champ,ids,order=1,prefilter=False,cval=-26.)
                deficits = np.maximum(4.7-valeurs,0)
                pertes.append(deficits.max()+np.sqrt(np.mean(deficits**2)))
            return 5*pertes[0]+2*pertes[1]+pertes[2]

        essais = []
        def ajouter(r,t):
            essais.append((evaluer(r,t,sondes),r,t))

        for p in lire(huit.OUT/(nom+".json"))["poses"]:
            ajouter(Rotation.from_quat(p["q"]),np.array(p["t"])+DZ)
        if pi:
            for r in [rot8,*Rotation.random(4200,random_state=rng)]:
                ajouter(r,points[0]-r.apply(gpio))
        for r in Rotation.random(7400, random_state=rng):
            pivot = rng.uniform([-53,-53,18],[53,53,132])
            ajouter(r,pivot-r.apply(centre))
        candidats = []
        essais.sort(key=lambda e:e[0])
        for _,r,t in essais[:80]:
            pivot = r.apply(centre)+t
            def placement(x):
                rr = Rotation.from_rotvec(np.radians(x[:3]))*r
                return rr, pivot+x[3:]-rr.apply(centre)
            res = optimize.minimize(lambda x:evaluer(*placement(x),sondes),np.zeros(6),
                                    method="Powell",bounds=[(-24,24)]*3+[(-14,14)]*3,
                                    options=dict(maxiter=7,xtol=.3,ftol=.007))
            for rr,tt in (placement(res.x),(r,t)):
                p = dict(q=rr.as_quat().tolist(), t=tt.tolist())
                candidats.append((evaluer(rr,tt,pts),p))
        selection = []
        for score,p in sorted(candidats,key=lambda x:x[0]):
            o = obj.transform(matrice(p))
            if any(o.min_gap(b,3.10)<3.05 for b in rigides):
                continue
            if tous_carters and any(o.min_gap(b,3.1)<3.05 for b in coques):
                continue
            if pi:
                r=Rotation.from_quat(p["q"])
                origine=r.apply(gpio)+p["t"]
                entree=bas.M.sphere(1.24,16).translate(origine)
                if any(entree.min_gap(b,3.1)<3.05 for b in [*ecran,*coques,*obstacles.values()]):
                    continue
                score+=.02*np.linalg.norm(origine-points[0])
            # Pénaliser l'intersection solide avec les six carters et les parois.
            volume = sum((o^b).volume() for b in [*obstacles.values(),*coques])
            selection.append((score+.005*volume,p,o))
        retenues[nom] = sorted(selection,key=lambda item:item[0])[:36]
        print(nom,len(selection),"placements aux jeux cibles",flush=True)
    if tous_carters:
        candidats=sorted(((s,nom,p) for nom,items in retenues.items() for s,p,_ in items),key=lambda a:a[0])
        fils.enregistrer(OUT/"henge-six-carters.json",candidats)
        return
    paires = []
    for a,p,pi in retenues[BASE]:
        for nom in CONVERTISSEURS:
            for b,q,henge in retenues[nom]:
                if pi.min_gap(henge,3.1)>=3.05:
                    paires.append((a+b,p,nom,q))
    if not paires:
        raise ValueError("Aucune paire retenue après contrôle des cibles")
    _,p,nom,q=min(paires,key=lambda a:a[0])
    fils.enregistrer(OUT/"choix.json",{**{n:s for n,s,_ in fixes},BASE:p,nom:q})


def verifier(preparer=False,mecanisme_seul=False):
    source, plan, points, selection = configuration()
    poses = lire(OUT/"choix.json")
    for nom,p in poses.items():
        if nom not in ("servo", "makermind"):
            selection.append((nom,p,equipement(source,nom).transform(matrice(p))))
    intervalles={a+" / "+b:x.min_gap(y,10.05) for (a,_,x),(b,_,y) in combinations(selection,2)}
    assert min(intervalles.values())>=3.05
    demandes={n:[*(f"mg90s_stewart_{i}" for i in range(1,7)),*huit.RODS] for n,_,_ in selection}
    if mecanisme_seul:
        dossier=OUT/"mecanisme"
        dossier.mkdir(exist_ok=True)
        cycle(selection,intervalles,9,dossier,controles_cibles=demandes,remplacer=huit.sept.HP)
        return
    if preparer:
        cycle(selection,intervalles,9,OUT,remplacer=huit.sept.HP,preparer_seulement=True)
        fil.calculer_champ(OUT,9)
        fil.passage(OUT,9)
        fil.affiner(OUT,9)
        return
    plan=lire(OUT/"fil-propose.json")
    extremites=fil.bornes(OUT,9)
    if not np.allclose(np.array(plan["points_avec_extremites_mm"])[[0,-1]],extremites[1:],atol=.001):
        raise ValueError("Le GPIO et le capteur doivent être raccordés au fil retenu")
    plan["implantation"] = poses
    plan["fichier_stl"] = "gpio-dht22-9mm.stl"
    fils.enregistrer(OUT/"fil-dht22.json",plan)
    cycle(selection,intervalles,9,OUT,controles_cibles=demandes,remplacer=huit.sept.HP,fil_dht=plan)
    mesures=fil.controler(OUT,plan,True,relire=True,extremites=extremites)
    fils.enregistrer(OUT/"jeux-fil.json",mesures)


def explorer_pi():
    """Recherche indépendante, GPIO libre, sur toute la grille intérieure de la rehausse."""
    source, _, _, fixes = configuration()
    # Laisser libre l'emplacement du Henge et du cordon pour cette recherche du Pi seul.
    exclus=(*huit.sept.precedent.centrale.CARTES, *huit.sept.HP, fil.FIL)
    haut,pied,_,coques=recherche.modele(source,exclus)
    terrain=recherche.terrain(haut,pied,coques,9)
    for _,_,objet in fixes:
        terrain=np.minimum(terrain,champ_obstacles([objet]))
    champ=np.pad(terrain,64,constant_values=-40)
    centres=np.argwhere(terrain>=0)
    resultat={}
    rotations=list(Rotation.create_group("O"))+list(Rotation.random(640,random_state=202609))
    for nom in ("pi-dessous","pi-dessus","pi-gauche","pi-droite"):
        obj=equipement(source,nom)
        # Le centre de recherche est sur le PCB afin de pouvoir utiliser les cellules intérieures.
        pivot=np.array([-28.,0.,0.])
        nuage=huit.sept.points(obj)-pivot
        pts=[]
        distances=np.full(len(nuage),np.inf)
        i=np.argmax(np.linalg.norm(nuage,axis=1))
        for _ in range(90):
            pts.append(nuage[i])
            distances=np.minimum(distances,np.sum((nuage-nuage[i])**2,axis=1))
            i=distances.argmax()
        nb=0
        meilleurs=[]
        for rot in rotations:
            ids=centres+64
            for d in np.rint(rot.apply(pts)/recherche.PAS).astype(int):
                ix=ids+d
                ids=ids[champ[tuple(ix.T)]>=3.]
                if not len(ids):
                    break
            nb+=len(ids)
            for centre in ids[:8]-64:
                meilleurs.append(dict(q=rot.as_quat().tolist(),t=(centre*recherche.PAS+recherche.ORIG-rot.apply(pivot)).tolist()))
        resultat[nom]=dict(orientations=len(rotations),centres=len(centres),retenus=nb,exemples=meilleurs[:40])
        print(nom,nb,"poses sur grille",flush=True)
        fils.enregistrer(OUT/"exploration-pi.json",resultat)


def confirmer(rejouer_plan=False):
    """Rejouer les six branches avec le Henge dégagé des six carters."""
    source,_,_,selection=configuration()
    if rejouer_plan:
        plan=lire(ETUDE/"fil-dht22-9mm.json")
        poses=plan["implantation"]
        nom=next(n for n in poses if n.startswith("henge"))
        p=poses[nom]
        henge=equipement(source,nom).transform(matrice(p))
        pose_pi=poses[BASE]
    else:
        nom,p,henge=choisir_henge(source)
        pose_pi=lire(OUT/"choix.json")[BASE]
        plan=lire(OUT/"fil-dht22.json")
    selection.extend([(BASE,pose_pi,equipement(source,BASE).transform(matrice(pose_pi))),(nom,p,henge)])
    poses={n:s for n,s,_ in selection}
    plan["implantation"]=poses
    dest=OUT/"six-carters"
    dest.mkdir(exist_ok=True)
    fils.enregistrer(dest/"choix.json",poses)
    fils.enregistrer(dest/"fil-dht22.json",plan)
    intervalles={a+" / "+b:x.min_gap(y,50.) for (a,_,x),(b,_,y) in combinations(selection,2)}
    assert min(intervalles.values())>=3.05
    demandes={n:[*(f"mg90s_stewart_{i}" for i in range(1,7)),*huit.RODS] for n,_,_ in selection}
    cycle(selection,intervalles,9,dest,controles_cibles=demandes,remplacer=huit.sept.HP,fil_dht=plan)
    mesures=fil.controler(dest,plan,True,relire=True,extremites=fil.bornes(dest,9))
    fils.enregistrer(dest/"jeux-fil.json",mesures)


def choisir_henge(source):
    c=bas.charger(OUT)
    essais=[]
    for rang,nom,p in lire(OUT/"henge-six-carters.json"):
        solide=equipement(source,nom).transform(matrice(p))
        conflits={}
        for g in c.geoms:
            if c.names[g] in bas.HENGE:
                continue
            for rs,ts in c.phases.values():
                for i in np.linspace(0,len(rs)-1,7,dtype=int):
                    voisin=c.shapes[g].transform(np.c_[rs[i,g],ts[i,g]])
                    ecart=solide.min_gap(voisin,3.10)
                    if ecart<3.05:
                        perte=3.05-ecart+(max(0.,(solide^voisin).volume())**(1/3) if ecart==0 else 0)
                        conflits[g]=max(conflits.get(g,0),perte)
        essais.append((max(conflits.values(),default=0)+.15*sum(conflits.values()),rang,nom,p,solide))
    _,_,nom,p,henge=min(essais,key=lambda e:e[:2])
    return nom,p,henge


def archiver():
    from penetrations_huit_mm import mesurer
    dest=OUT/"six-carters"
    r=lire(dest/"resultat.json")
    wire=lire(dest/"jeux-fil.json")
    plan=lire(dest/"fil-dht22.json")
    c=bas.charger(dest)
    obstacles=[g for g in c.geoms if c.names[g].startswith("mg90s_stewart_")]
    assert len(obstacles)==6
    ecarts={}
    for nom,rep in ((BASE,[BASE]),("henge",bas.HENGE)):
        obj=bas.union(bas.fixe(c,n) for n in rep)
        # Le repère du contrôle suit le torse. Les six carters et les cartes y sont fixes.
        rot,trans=c.phases["repos"]
        row={}
        for g in obstacles:
            for rs,ts in c.phases.values():
                assert np.allclose(rs[:,g],rot[0,g],rtol=0,atol=1e-8)
                assert np.allclose(ts[:,g],trans[0,g],rtol=0,atol=1e-7)
            autre=c.shapes[g].transform(np.c_[rot[0,g],trans[0,g]])
            row[c.names[g]]=obj.min_gap(autre,200)
        ecarts[nom]=row
    assert min(min(v.values()) for v in ecarts.values())>=3
    pi=bas.fixe(c,BASE)
    rs,ts=c.phases["repos"]
    interferences={}
    for nom in (huit.RODS[4],huit.RODS[5],"xl_330/neck_reference_3dprint"):
        g=next(g for g in c.geoms if c.names[g]==nom)
        interferences[nom]=mesurer(pi,c.shapes[g].transform(np.c_[rs[-1,g],ts[-1,g]]))
    h=bas.union(bas.fixe(c,n) for n in bas.HENGE)
    conflits_henge={}
    for nom in (huit.RODS[1],huit.RODS[2],"S2_adaptateur"):
        g=next(g for g in c.geoms if c.names[g]==nom)
        conflits_henge[nom]=mesurer(h,c.shapes[g].transform(np.c_[rs[-1,g],ts[-1,g]]))
    for phase in PHASES:
        assert min(e["min_borne_mm"] for e in wire[phase].values())>=3
    info=dict(hauteur_ajoutee_mm=9,entraxe_adaptateurs_mm=40,cycle=r,
              carters_sur_les_trois_phases_mm=ecarts,jeux_fil=wire,
              translations_axiales_pi_fin_dodo=interferences,translations_axiales_henge_fin_dodo=conflits_henge,
              exploration_pi=lire(OUT/"exploration-pi.json"))
    fils.enregistrer(ETUDE/"mesures-implantation-9mm.json",info)
    fils.enregistrer(ETUDE/"fil-dht22-9mm.json",plan)


if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    if sys.argv[1]=="chercher":
        chercher()
    elif sys.argv[1]=="cycle":
        verifier()
    elif sys.argv[1]=="fil":
        verifier(preparer=True)
    elif sys.argv[1]=="mecanisme":
        verifier(mecanisme_seul=True)
    elif sys.argv[1]=="volume":
        explorer_pi()
    elif sys.argv[1]=="carters":
        chercher(tous_carters=True)
    elif sys.argv[1]=="confirmer":
        confirmer()
    elif sys.argv[1]=="archiver":
        archiver()
    elif sys.argv[1]=="rejouer":
        confirmer(rejouer_plan=True)
