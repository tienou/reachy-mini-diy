"""Coimplantation Pi, haut-parleur et Henge sur la coque Pollen rehaussée de 7 mm."""
import json
import sys
from itertools import combinations, product

import numpy as np
from scipy import ndimage, optimize
from scipy.spatial.transform import Rotation

import implantation_six_mm as precedent
from inclinaison_centrale import ajouter_au_champ, bas, cycle, equipement, fils, matrice, recherche

HAUTEUR = 7
DEST = recherche.OUT / "trio-mobile-7-mm"
PRIORITE_TIGES = False
RESERVER_PIED = False
SERVO_EXACTE = False
HP = ("hp_5w_gabarit", "bague_hp_essai")
NOMS = (*precedent.NOMS, "makermind")


def servo(c):
    precedent.H = HAUTEUR
    precedent.ANGLE = 12 if RESERVER_PIED else 3
    return precedent.servo(c)


def objet(c, nom):
    if nom == "makermind":
        return bas.union(bas.fixe(c, n) for n in HP)
    return equipement(c, nom)


def branche(n):
    return n.startswith(("stewart_link_rod", "dc15_a01_horn_dummy", "mg90s_stewart_",
                         "xl_330/stewart_link_ball")) or (len(n)>2 and n[0]=="S" and n[1].isdigit() and n[2]=="_")


def preparer():
    c = bas.charger(bas.SOURCE)
    haut, pied, obstacles, coques = recherche.modele(c, (*precedent.centrale.CARTES, *HP))
    vide = np.zeros_like(haut)
    interieur = recherche.terrain(vide, vide, coques, HAUTEUR)
    tout = recherche.terrain(haut, pied, coques, HAUTEUR)
    for i, forme in enumerate(coques):
        interieur = ajouter_au_champ(interieur, forme.translate([0, 0, 0 if i==2 else HAUTEUR]))
    interieur = ajouter_au_champ(interieur, servo(c)[1])
    branches = precedent.grille(obstacles, [n for n in obstacles if branche(n)])
    np.savez(DEST/"champs.npz", interieur=interieur, branches=branches.astype("float32"), tout=tout)


def lire_champs():
    source = recherche.OUT/("trio-mobile-7-mm-pied" if RESERVER_PIED else "trio-mobile-7-mm")
    with np.load(source/"champs.npz") as f:
        interieur, branches, tout = [f[n] for n in ("interieur","branches","tout")]
    if PRIORITE_TIGES:
        tiges = np.load(recherche.OUT/"trio-mobile-7-mm-tiges"/"tiges.npy")
        if RESERVER_PIED:
            tiges=np.minimum(tiges,np.load(source/"pied.npy"))
        return np.minimum.reduce([interieur-4, tiges-7, tout+5]),interieur,tiges
    # La marge renforcée privilégie des implantations intérieures, autour du mécanisme.
    return np.minimum.reduce([interieur-3, branches-2, tout]), interieur, branches


def points(obj):
    return bas.etude.compacter(recherche.nuage(obj), 2.5)


def pertes(pts, pose, champs):
    m = matrice(pose)
    xyz = ((pts @ m[:,:3].T + m[:,3] - recherche.ORIG) / recherche.PAS).T
    scores = []
    for champ in champs:
        jeu = ndimage.map_coordinates(champ, xyz, order=1, cval=-24, prefilter=False)
        manque = np.maximum(3.9-jeu, 0)
        scores.append(float(manque.max() + np.sqrt(np.mean(manque**2))))
    return scores


def chercher(noms):
    c = bas.charger(bas.SOURCE)
    champs = lire_champs()
    for nom in noms:
        obj = objet(c, nom)
        candidats = recherche.chercher(champs[0], obj)
        if PRIORITE_TIGES:
            for p in json.loads((DEST.parent/"trio-mobile-7-mm"/(nom+".json")).read_bytes()):
                candidats.append(dict(q=p["q"],t=p["t"]))
        # Réévaluer les préplacements du Pi et du Henge sur le nouveau volume libéré.
        if nom != "makermind":
            for path in (recherche.OUT/"inclinee-6-mm").glob(nom+"_*.json"):
                for p in json.loads(path.read_bytes()):
                    candidats.append(dict(q=p["q"], t=(np.array(p["t"])+[0,0,1]).tolist()))
        pts = points(obj)
        for p in candidats:
            p["pertes"] = pertes(pts, p, champs)
        fils.enregistrer(DEST/(nom+".json"), candidats)
        print(nom, len(candidats), flush=True)


def famille(n):
    return n.split("-")[0]


def lire_groupes(c):
    groupes = {}
    controleur = servo(c)[1]
    source = DEST.with_name("trio-mobile-7-mm-pied") if SERVO_EXACTE else DEST
    for nom in NOMS:
        obj = objet(c, nom)
        liste = json.loads((source/(nom+".json")).read_bytes())
        vues = []
        for p in sorted(liste, key=lambda a: sum(a["pertes"])):
            m = matrice(p)
            if any(np.linalg.norm(m-v) < .75 for v in vues):
                continue
            solide = obj.transform(m)
            if SERVO_EXACTE and solide.min_gap(controleur,3.1)<3.05:
                continue
            vues.append(m)
            groupes.setdefault(famille(nom), []).append((nom,p,solide))
            if len(vues)==16:
                break
    return [groupes[n] for n in ("pi","makermind","henge")]


def penalite(p):
    tout, bord, branches = p["pertes"]
    if PRIORITE_TIGES:
        return tout + 6*bord + 7*branches
    return tout + 3*bord + 2*branches


def combiner(groupes):
    couts = [np.array([penalite(p) for _,p,_ in g]) for g in groupes]
    score = couts[0][:,None,None] + couts[1][None,:,None] + couts[2][None,None,:]
    for i,j in combinations(range(3),2):
        grille = np.zeros((len(groupes[i]),len(groupes[j])))
        for a,(_,_,u) in enumerate(groupes[i]):
            for b,(_,_,v) in enumerate(groupes[j]):
                jeu = u.min_gap(v,3.1)
                if jeu<3.05:
                    grille[a,b] = 100 + 5*(3.05-jeu) + abs((u^v).volume())**(1/3)
        shape = [1,1,1]
        shape[i],shape[j] = grille.shape
        score += grille.reshape(shape)
    indices=np.unravel_index(score.argmin(),score.shape)
    return [g[i] for g,i in zip(groupes,indices)]


def ajuster(c, choix, champs):
    controleur = servo(c)[1] if SERVO_EXACTE else None
    for _ in range(2):
        for i in (0,2,1):
            nom, p, _solide = choix[i]
            champ = champs[1]
            autres = [v for j,(_,_,v) in enumerate(choix) if j!=i]
            if controleur is not None:
                autres.append(controleur)
            for v in autres:
                champ = ajouter_au_champ(champ, v)
            obj = objet(c,nom)
            pts = points(obj)
            m = matrice(p)
            milieu = np.mean(np.reshape(obj.bounding_box(), (2,3)), axis=0)
            pivot = m[:,:3] @ milieu + m[:,3]
            def placement(x):
                r = Rotation.from_rotvec(np.radians(x[3:])).as_matrix() @ m[:,:3]
                return dict(t=(pivot+x[:3]-r@milieu).tolist(), q=Rotation.from_matrix(r).as_quat().tolist())
            def cout(x):
                vals = pertes(pts, placement(x), (champs[0],champ,champs[2]))
                return penalite({"pertes":vals})
            opt = optimize.minimize(cout, np.zeros(6), method="Powell", bounds=[(-11,11)]*3+[(-23,23)]*3,
                                    options=dict(maxiter=14, xtol=.04, ftol=.001))
            pose = placement(opt.x)
            nouv = obj.transform(matrice(pose))
            if opt.fun < cout(np.zeros(6)) and all(nouv.min_gap(v,3.1)>=3.03 for v in autres):
                choix[i] = (nom,pose,nouv)


def verifier():
    c = bas.charger(bas.SOURCE)
    champs = lire_champs()
    groupes = lire_groupes(c)
    choix = combiner(groupes)
    ajuster(c,choix,champs)
    selection = [("servo",*servo(c)), *choix]
    ecarts = {a+" / "+b: u.min_gap(v,4.) for (a,_,u),(b,_,v) in combinations(selection,2)}
    noms = set(c.names.values())
    cibles = {n:[g for g in noms if branche(g) and g!="xl_330/stewart_link_ball__2"] for n,_,_ in selection}
    for n in cibles:
        cibles[n].extend(precedent.HENGE)
    fils.enregistrer(DEST/"choix.json",{n:p for n,p,_ in selection})
    cycle(selection,ecarts,HAUTEUR,DEST,controles_cibles=cibles,remplacer=HP)


if __name__=="__main__":
    if "--pied" in sys.argv:
        sys.argv.remove("--pied")
        RESERVER_PIED=PRIORITE_TIGES=True
        DEST=DEST.with_name(DEST.name+"-pied")
    if "--tiges" in sys.argv:
        sys.argv.remove("--tiges")
        PRIORITE_TIGES=True
        DEST=DEST.with_name(DEST.name+"-tiges")
    if "--servo-exacte" in sys.argv:
        sys.argv.remove("--servo-exacte")
        if not RESERVER_PIED:
            raise ValueError("Le contrôle renforcé utilise les candidats de --pied.")
        SERVO_EXACTE=True
        DEST=DEST.with_name(DEST.name+"-servo")
    DEST.mkdir(exist_ok=True)
    if sys.argv[1]=="champ" and RESERVER_PIED:
        preparer()
        c=bas.charger(recherche.OUT/"cycle-7")
        filtre=np.full(recherche.DIM,100,dtype="float32")
        plateau=bas.etude.ref.base.mono.CAO.parent/"build"/"variante-46-pleine"/"body_turning_3dprint-equipe.stl"
        for solide in (bas.fixe(c,"bearing_6012zz"), recherche.lire_stl(plateau)):
            filtre=ajouter_au_champ(filtre,solide)
        np.save(DEST/"pied.npy",filtre)
    elif sys.argv[1]=="champ" and PRIORITE_TIGES:
        c=bas.charger(recherche.OUT/"cycle-7")
        champ=np.full(recherche.DIM,100,dtype="float32")
        for g in c.geoms:
            if not c.names[g].startswith("stewart_link_rod"):
                continue
            occ=np.zeros(recherche.DIM,bool)
            pts=recherche.nuage(c.shapes[g])
            for rs,ts in c.phases.values():
                for i in np.linspace(0,len(ts)-1,min(60,len(ts)),dtype=int):
                    ix=np.rint((pts@rs[i,g].T+ts[i,g]-recherche.ORIG)/recherche.PAS).astype(int)
                    ix=ix[((ix>=0)&(ix<recherche.DIM)).all(1)]
                    occ[tuple(ix.T)]=1
            dist=(ndimage.distance_transform_edt(~occ)-ndimage.distance_transform_edt(occ))*recherche.PAS
            champ=np.minimum(champ,dist)
        np.save(DEST/"tiges.npy",champ.astype("float32"))
    elif sys.argv[1]=="champ":
        preparer()
    elif sys.argv[1]=="chercher":
        chercher(sys.argv[2:])
    elif sys.argv[1]=="cycle":
        verifier()
