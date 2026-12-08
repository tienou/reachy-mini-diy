"""Corps +8 mm : conserver le MakerMind dans son repère de montage à +7 mm."""
import json
import re
import sys
from itertools import combinations

import numpy as np
from scipy import ndimage, optimize
from scipy.spatial.transform import Rotation

import implantation_sept_mm as sept
from inclinaison_centrale import ajouter_au_champ, bas, cycle, equipement, fils, matrice, recherche

H = 8
OUT = recherche.OUT / "hp-fixe-8-mm"
ETUDE_7 = recherche.OUT / "trio-mobile-7-mm"
NOMS = sept.precedent.NOMS
RODS = ["stewart_link_rod"+(f"_{i}" if i>1 else "")+"/stewart_link_rod" for i in range(1,7)]


def fixes(c):
    selection = []
    ref = json.loads((ETUDE_7/"choix.json").read_bytes())
    for nom in ("servo","makermind"):
        p = dict(ref[nom])
        p["t"] = (np.array(p["t"])+[0,0,H-7]).tolist()
        selection.append((nom,p,sept.objet(c,nom).transform(matrice(p))))
    return selection


def branche(n):
    m = re.fullmatch(r"(?:mg90s_stewart_|S)([1-6])(?:_.*)?",n)
    if m:
        return int(m[1])
    if n in RODS:
        return RODS.index(n)+1
    m = re.fullmatch(r"dc15_a01_horn_dummy(?:_([2-6]))?/stewart_link_ball",n)
    return int(m[1] or 1) if m else None


def cible(n,pi):
    return branche(n) in ((5,6) if pi else (1,2)) or (pi and n=="fil_option_dht22")


def preparer():
    c=bas.charger(bas.SOURCE)
    haut,pied,obs,coques=recherche.modele(c,(*sept.precedent.centrale.CARTES,*sept.HP))
    vide=np.zeros_like(haut)
    bord=recherche.terrain(vide,vide,coques,H)
    tout=recherche.terrain(haut,pied,coques,H)
    for i,coque in enumerate(coques):
        bord=ajouter_au_champ(bord,coque.translate([0,0,0 if i==2 else H]))
    verrou=bord.copy()
    for _,_,obj in fixes(c):
        verrou=ajouter_au_champ(verrou,obj)
    sept.precedent.H=H
    terrains={}
    for famille,pi in (("pi",True),("henge",False)):
        names=[n for n in obs if cible(n,pi)]
        if not names or pi and "fil_option_dht22" not in names:
            raise ValueError(names)
        champ=sept.precedent.grille(obs,names)
        for n in names:
            fixe,poses=obs[n]
            if len(poses)==1:
                champ=ajouter_au_champ(champ,poses[0].translate([0,0,0 if fixe else H]))
        terrains[famille]=champ
    pied_tiges=sept.precedent.grille(obs,[*sept.precedent.HENGE,*RODS])
    for n in sept.precedent.HENGE:
        fixe,poses=obs[n]
        pied_tiges=ajouter_au_champ(pied_tiges,poses[0].translate([0,0,0 if fixe else H]))
    np.savez(OUT/"champs.npz",tout=tout,bord=bord,verrou=verrou,pied_tiges=pied_tiges,**terrains)


def chercher(nom):
    c=bas.charger(bas.SOURCE)
    obj=equipement(c,nom)
    pts=sept.points(obj)
    pi=nom.startswith("pi")
    positions=[]
    with np.load(OUT/"champs.npz") as f:
        cle="pi" if pi else "henge"
        cible=f[cle]
        tout,verrou,pied,bord=(f[n] for n in ("tout","verrou","pied_tiges","bord"))
    champs=(tout,verrou,cible,pied)
    for a,b,d in ((4,4,3),(7,12,5),(5,7,10)):
        champ=np.minimum.reduce([tout,verrou-a,cible-b,pied-d])
        positions.extend(recherche.chercher(champ,obj))
    for dossier in (ETUDE_7,ETUDE_7.with_name(ETUDE_7.name+"-pied")):
        for p in json.loads((dossier/(nom+".json")).read_bytes()):
            positions.append(dict(q=p["q"],t=(np.array(p["t"])+[0,0,1]).tolist()))
    for p in positions:
        p["pertes"]=sept.pertes(pts,p,champs)
    def score(p):
        a,b,d,e=p["pertes"]
        return a+3*b+4*d+2*e
    # Affiner autour de positions distinctes avec le haut-parleur et la Servo déjà en place.
    poses=[]
    centre=np.mean(np.reshape(obj.bounding_box(),(2,3)),axis=0)
    for p in sorted(positions,key=score):
        m=matrice(p)
        if any(np.linalg.norm(m-v)<2 for v in poses):
            continue
        poses.append(m)
        pivot=m[:,:3]@centre+m[:,3]
        def place(x):
            rot=Rotation.from_rotvec(np.radians(x[3:])).as_matrix()@m[:,:3]
            return dict(q=Rotation.from_matrix(rot).as_quat().tolist(),t=(pivot+x[:3]-rot@centre).tolist())
        def cout(x):
            return score({"pertes":sept.pertes(pts,place(x),champs)})
        res=optimize.minimize(cout,np.zeros(6),method="Powell",bounds=[(-12,12)]*3+[(-30,30)]*3,
                              options=dict(maxiter=14,xtol=.05,ftol=.002))
        pose=place(res.x)
        pose["pertes"]=sept.pertes(pts,pose,champs)
        positions.append(pose)
        if len(poses)>=10:
            break
    blocs=[u for _,_,u in fixes(c)]
    moteur=(5,6) if pi else (1,2)
    noms=[f"mg90s_stewart_{i}" for i in moteur]+(["fil_option_dht22"] if pi else [])
    cibles=[bas.fixe(c,n).translate([0,0,H]) for n in noms]
    retenues=[]
    vues=set()
    for p in sorted(positions,key=score):
        m=matrice(p)
        cle=tuple(np.round(m.flatten(),3))
        if cle in vues: continue
        vues.add(cle)
        solide=obj.transform(m)
        if any(solide.min_gap(u,3.1)<3.05 for u in blocs+cibles):
            continue
        xyz=((pts@m[:,:3].T+m[:,3]-recherche.ORIG)/recherche.PAS).T
        p["bord"]=float(ndimage.map_coordinates(bord,xyz,order=1,cval=-24,prefilter=False).min())
        retenues.append(p)
    fils.enregistrer(OUT/(nom+".json"),dict(poses=retenues,evaluees=len(vues)))


def cout_grille(p):
    a,b,d,e=p["pertes"]
    return 2*a+3*b+4*d+2*e+3*max(0,3.05-p["bord"])


def explorer_volume(nom):
    """Essayer chaque centre de la grille intérieure avec un jeu progressivement relâché."""
    c=bas.charger(bas.SOURCE)
    obj=equipement(c,nom)
    pts=sept.points(obj)
    milieu=np.mean(np.reshape(obj.bounding_box(),(2,3)),axis=0)
    pts=pts-milieu
    # Sondes réparties sur la pièce ; elles servent seulement à éliminer des placements.
    sondes=[]
    distances=np.full(len(pts),np.inf)
    index=np.argmax(np.sum(pts**2,axis=1))
    for _ in range(72):
        sondes.append(pts[index])
        distances=np.minimum(distances,np.sum((pts-pts[index])**2,axis=1))
        index=distances.argmax()
    with np.load(OUT/"champs.npz") as f:
        terrain=np.minimum.reduce([f["verrou"],f["tout"],f["pied_tiges"],f["pi" if nom.startswith("pi") else "henge"]])
        centres=np.argwhere(f["bord"]>0)
    rotations=list(Rotation.create_group("O"))+list(Rotation.random(640,random_state=814))
    seuils=[3.,1.,-2.]
    nb=[0]*len(seuils)
    candidats=[]
    # Une bordure constante donne un index valide même si le cordon dépasse largement la coque.
    pad=int(np.ceil(np.max(np.linalg.norm(pts,axis=1))/recherche.PAS))+2
    champ=np.pad(terrain,pad,constant_values=-40.)
    for rot in rotations:
        decal=np.rint(rot.apply(sondes)/recherche.PAS).astype(int)
        ids=centres+pad
        mini=np.full(len(ids),100,dtype="float32")
        for delta in decal:
            if not len(ids): break
            xyz=ids+delta
            mini=np.minimum(mini,champ[tuple(xyz.T)])
            garder=mini>=seuils[-1]
            ids,mini=ids[garder],mini[garder]
        for i,s in enumerate(seuils):
            nb[i]+=int(np.count_nonzero(mini>=s))
        if len(ids):
            j=mini.argmax()
            xyz=(ids[j]-pad)*recherche.PAS+recherche.ORIG
            candidats.append(dict(q=rot.as_quat().tolist(),t=(xyz-rot.apply(milieu)).tolist(),jeu_sondes=float(mini[j])))
    rapport=dict(orientations=len(rotations),centres=len(centres),sondes=len(sondes),seuils=seuils,
                 placements_sur_grille=nb,meilleurs=sorted(candidats,key=lambda p:-p["jeu_sondes"])[:20])
    fils.enregistrer(OUT/(nom+"-volume.json"),rapport)


def classer(noms):
    c=bas.charger(bas.SOURCE)
    _,_,obs,coques=recherche.modele(c,(*sept.precedent.centrale.CARTES,*sept.HP))
    for i,coque in enumerate(coques):
        obs[f"coque_{i}"]=(i==2,[coque])
    for nom in noms:
        poses=json.loads((OUT/(nom+".json")).read_bytes())["poses"]
        # Garder des poses variées, dont des solutions dans les limites de la coque.
        essais=[]
        for critere in (cout_grille,lambda p:(max(0,3.05-p["bord"]),cout_grille(p))):
            for p in sorted(poses,key=critere)[:10]:
                if p not in essais: essais.append(p)
        obj=equipement(c,nom)
        mesures=recherche.classer(obj,essais,H,obs)
        fils.enregistrer(OUT/(nom+"-maillages.json"),[p for p,_ in mesures])


def selectionner(c,maillages):
    groupes=[[],[]]
    for nom in NOMS:
        obj=equipement(c,nom)
        if maillages:
            poses=json.loads((OUT/(nom+"-maillages.json")).read_bytes())
        else:
            poses=json.loads((OUT/(nom+".json")).read_bytes())["poses"]
        for p in poses:
            rang=cout_grille(p)
            if maillages:
                # Priorité aux objectifs de l'essai puis au volume intérieur et aux autres jeux.
                pb=p["ecarts"]
                def manque(k):
                    jeu,volume=pb[k]
                    return 3.03-jeu+volume**(1/3)
                cibles=[k for k in pb if cible(k,nom.startswith("pi")) or k in RODS or k in sept.precedent.HENGE]
                priorite=max((manque(k) for k in cibles),default=0)
                rang=15*priorite+2*p["score"]+4*max(0,3.05-p["bord"])+.03*rang
            groupes[int(nom.startswith("henge"))].append((rang,nom,p,obj.transform(matrice(p))))
    groupes=[sorted(g,key=lambda x:x[0]) for g in groupes]
    meilleur=None
    for pi in groupes[0]:
        if meilleur and pi[0]+groupes[1][0][0]>=meilleur[0]: break
        for h in groupes[1]:
            rang=pi[0]+h[0]
            if meilleur and rang>=meilleur[0]: break
            if pi[3].min_gap(h[3],3.1)>=3.05:
                meilleur=(rang,pi,h)
                break
    if meilleur is None:
        raise ValueError("Aucune paire préqualifiée")
    return [v[1:] for v in meilleur[1:]]


def verifier(maillages=False):
    c=bas.charger(bas.SOURCE)
    selection=fixes(c)+selectionner(c,maillages)
    noms=set(c.names.values())
    cibles={}
    for n,_,_ in selection:
        detail={s for s in noms if (n.startswith("pi") or n.startswith("henge")) and cible(s,n.startswith("pi"))}
        cibles[n]=sorted(detail|set(RODS)|set(sept.precedent.HENGE))
    intervalles={a+" / "+b:u.min_gap(v,4.) for (a,_,u),(b,_,v) in combinations(selection,2)}
    assert min(intervalles.values())>=3.05
    destination=OUT/"maillages" if maillages else OUT
    destination.mkdir(exist_ok=True)
    fils.enregistrer(destination/"choix.json",{n:p for n,p,_ in selection})
    plan=None
    if maillages:
        from fil_huit_mm import ETUDE
        plan=json.loads((ETUDE/"fil-dht22-8mm.json").read_bytes())
        for nom,pose,_ in selection:
            if not np.allclose(matrice(pose),matrice(plan["implantation"][nom]),rtol=0,atol=1e-5):
                raise ValueError(f"Le trajet du DHT22 doit être revérifié pour la nouvelle pose de {nom}")
    cycle(selection,intervalles,H,destination,controles_cibles=cibles,remplacer=sept.HP,fil_dht=plan)


def rotules(maillages):
    dest=OUT/"maillages" if maillages else OUT
    c=bas.charger(dest)
    billes=[g for g in c.geoms if c.names[g]=="xl_330/stewart_link_ball__2"]
    rs,ts=c.phases["repos"]
    formes=[c.shapes[g].transform(np.c_[rs[0,g],ts[0,g]]) for g in billes]
    d=np.array([[bas.fixe(c,n).min_gap(b,60.) for b in formes] for n in RODS])
    ids=d.argmin(axis=1)
    if len(set(ids))!=6 or np.min(np.diff(np.sort(d)[:,:2],axis=1))<1:
        raise ValueError("Association des six rotules ambiguë")
    poses=json.loads((dest/"choix.json").read_bytes())
    # Contrôler le Pi et les départs du Henge sur leurs propres maillages relus.
    pi=next(n for n in poses if n.startswith("pi"))
    h=bas.union(bas.fixe(c,n) for n in ("henge","henge_connectique"))
    mesures={}
    for obj,branches in [(bas.fixe(c,pi),(5,6)),(h,(1,2))]:
        for i in branches:
            mesures[f"S{i}"]=c.measure(obj,[billes[ids[i-1]]],10.05)
    fils.enregistrer(dest/"rotules.json",mesures)


if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    if sys.argv[1]=="champ":
        preparer()
    elif sys.argv[1]=="chercher":
        for nom in sys.argv[2:]:
            chercher(nom)
    elif sys.argv[1]=="classer":
        classer(sys.argv[2:])
    elif sys.argv[1]=="volume":
        for nom in sys.argv[2:]:
            explorer_volume(nom)
    elif sys.argv[1]=="cycle":
        verifier("--maillages" in sys.argv)
    elif sys.argv[1]=="rotules":
        rotules("--maillages" in sys.argv)
