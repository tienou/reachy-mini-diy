"""Rehausse totale de 6 mm, Servo centrale inclinée, dégagement des obstacles nommés."""
import json
import sys
import numpy as np
from scipy import ndimage
from scipy.optimize import linear_sum_assignment, minimize
from scipy.spatial.transform import Rotation

import inclinaison_centrale as centrale
from inclinaison_centrale import bas, fils, recherche

H = 6
ANGLE = 3
OUT = recherche.OUT/"inclinee-6-mm"
PI = ("mg90s_stewart_3","mg90s_stewart_4","stewart_link_rod_4/stewart_link_rod",
      "stewart_link_rod_3/stewart_link_rod","dc15_a01_horn_dummy_3/stewart_link_ball",
      "dc15_a01_horn_dummy_4/stewart_link_ball","S3_adaptateur","S3_palonnier_fourni",
      "S3_fixations_m2","S3_vis_m3x18","S3_ecrou_frein_m3","S4_adaptateur",
      "S4_palonnier_fourni","S4_fixations_m2","S4_ecrou_bas_m3","S4_vis_m3x13_5")
HENGE = ("bearing_6012zz","body_foot_3dprint/body_turning_3dprint")
NOMS = (*centrale.CONFIGS,"henge-axial")


def servo(c):
    pivot=np.array(bas.etude.lire("classement-baie.json")[0]["centre"])+[0,0,5]
    axe=np.array([1,0,0]) if ANGLE==3 else np.array([0,1,0])
    r=Rotation.from_rotvec(np.radians(ANGLE)*axe)
    m=np.c_[r.as_matrix(),pivot+np.array([0,0,H-5-3])-r.apply(pivot)]
    p=dict(angle=ANGLE,axe=0 if ANGLE==3 else 90,q=r.as_quat().tolist(),delta=[0,0,-3])
    obj=centrale.equipement(c,"servo").transform(m)
    # La matrice s'applique à la géométrie de référence à +5 mm.
    p["t"]=m[:,3].tolist()
    return p,obj


def grille(obstacles,cibles):
    occ=np.zeros(recherche.DIM,bool)
    for nom in cibles:
        fixe,formes=obstacles[nom]
        for obj in formes[::max(1,len(formes)//18)]:
            pts=recherche.P.nuage(obj,1.4)+np.array([0,0,0 if fixe else H])
            idx=np.rint((pts-recherche.ORIG)/recherche.PAS).astype(int)
            idx=idx[((idx>=0)&(idx<recherche.DIM)).all(1)]
            occ[tuple(idx.T)]=1
    return (ndimage.distance_transform_edt(~occ)-ndimage.distance_transform_edt(occ))*recherche.PAS


def explorer(nom,renfort):
    c=bas.charger(bas.SOURCE)
    _,controleur=servo(c)
    haut,pied,obs,coques=recherche.modele(c,centrale.CARTES)
    champ=recherche.terrain(haut,pied,coques,H)
    if renfort>=4:
        # Chercher d'abord dans le volume intérieur qui respecte les pièces
        # imposées, puis mesurer chaque autre obstacle sur les mêmes poses.
        champ=champ+12.
    champ=centrale.ajouter_au_champ(champ,controleur)
    cibles=PI if nom.startswith("pi") else HENGE
    if renfort:
        champ=np.minimum(champ,grille(obs,cibles)-6.)
    if renfort>=2:
        # Réserver aussi le voisinage des neuf prises de la Servo.
        champ=np.minimum(champ,grille({"servo":(True,[controleur])},["servo"])-8.)
    # Conserver aussi les vraies surfaces de coque pendant la recherche.
    for i,coque in enumerate(coques):
        coque=coque.translate([0,0,H if i!=2 else 0])
        champ=np.minimum(champ,grille({"surface":(True,[coque])},["surface"])-(6. if renfort>=3 else 0.))
        obs[f"coque_{i}"]=(True,[coque])
    if renfort>=3:
        vide=np.zeros_like(haut)
        champ=np.minimum(champ,recherche.terrain(vide,vide,coques,H)-6.)
    obj=centrale.equipement(c,nom)
    poses=recherche.chercher(champ,obj)
    # Les candidats d'autres orientations du cycle précédent servent de
    # points de départ supplémentaires pour le classement sur le modèle +6.
    if not renfort:
        for p in centrale.lire(nom+".json"):
            poses.append(dict(t=(np.array(p["t"])+[0,0,1]).tolist(),q=p["q"],score_grille=0.))
    obs["Servo 2040 inclinee"]=(True,[controleur])
    rang=recherche.classer(obj,poses,H,obs)
    fils.enregistrer(OUT/f"{nom}_{renfort}.json",[p for p,_ in rang])


def candidats(nom,c,bord):
    obj=centrale.equipement(c,nom)
    pts=recherche.P.nuage(obj,1.1)
    poses=[]
    for path in sorted(OUT.glob(nom+"_*.json")):
        for p in json.loads(path.read_bytes()):
            trans=centrale.matrice(p)
            coords=((pts@trans[:,:3].T+trans[:,3]-recherche.ORIG)/recherche.PAS).T
            marge=float(ndimage.map_coordinates(bord,coords,order=1,cval=-16,prefilter=False).min())
            p["enveloppe_grille_mm"]=round(marge,3)
            p["score"]=max(p["score"],max(0.,3.03-marge))
            poses.append((nom,p,obj.transform(trans)))
    return poses


def manque(jeu,vol):
    return max(0.,3.03-jeu)+vol**(1/3)


def defaut(p,cibles):
    return max((manque(*val) for n,val in p["ecarts"].items() if n in cibles),default=0.)


def associer(simuler=True):
    c=bas.charger(bas.SOURCE)
    sp,s=servo(c)
    vide=np.zeros(recherche.DIM,bool)
    coques=[bas.fixe(c,n) for n in (bas.COQUE,bas.etude.ref.COQUE,"body_foot_3dprint/body_foot_3dprint")]
    bord=recherche.terrain(vide,vide,coques,H)
    groupes=[[x for n in NOMS if n.startswith(famille) for x in candidats(n,c,bord)] for famille in ("pi","henge")]
    effectifs=[len(g) for g in groupes]
    # Chaque obstacle nommé et la Servo centrale doivent d'abord être dégagés.
    for i,(g,cibles) in enumerate(zip(groupes,(PI,HENGE))):
        admissibles=[x for x in g if defaut(x[1],(*cibles,"Servo 2040 inclinee"))==0]
        groupes[i]=sorted(admissibles or g,key=lambda x:(defaut(x[1],(*cibles,"Servo 2040 inclinee")),x[1]["score"]))
    meilleur=None
    for pi in groupes[0]:
        for h in groupes[1]:
            borne=max(pi[1]["score"],h[1]["score"])+.22*(pi[1]["score"]+h[1]["score"])
            coques=("coque_0","coque_1","coque_2")
            paroi=max(0.,3.03-pi[1]["enveloppe_grille_mm"],3.03-h[1]["enveloppe_grille_mm"],
                      defaut(pi[1],coques),defaut(h[1],coques))
            if meilleur and meilleur[0][0]==0 and (paroi,borne)>=meilleur[0][1:]: continue
            jeu=pi[2].min_gap(h[2],4)
            cible=max(defaut(pi[1],(*PI,"Servo 2040 inclinee")),defaut(h[1],(*HENGE,"Servo 2040 inclinee")),max(0.,3.03-jeu))
            rang=(cible,paroi,borne)
            if meilleur is None or rang<meilleur[0]: meilleur=(rang,pi,h,jeu)
    _,pi,h,jeu=meilleur
    selection=[("servo",sp,s),pi,h]
    intervalles=dict(servo_pi=s.min_gap(pi[2],4),servo_henge=s.min_gap(h[2],4),pi_henge=jeu,
                     pi_retenus=len(groupes[0]),henge_retenus=len(groupes[1]))
    intervalles["placements_etudies"]={"pi":effectifs[0],"henge":effectifs[1]}
    fils.enregistrer(OUT/"choix.json",{n:p for n,p,_ in selection})
    if simuler:
        destination=OUT/"cycle-final"
        destination.mkdir(exist_ok=True)
        centrale.cycle(selection,intervalles,H,destination,{pi[0]:PI,h[0]:HENGE})


def affiner(nom):
    """Chercher autour des meilleures poses avec les deux autres cartes en place."""
    c=bas.charger(bas.SOURCE)
    choix=json.loads((OUT/"ancrage.json").read_bytes())
    famille="pi" if nom.startswith("pi") else "henge"
    autre=next(n for n in choix if n!="servo" and not n.startswith(famille))
    ancre=centrale.equipement(c,autre).transform(centrale.matrice(choix[autre]))
    _,controleur=servo(c)
    haut,pied,obs,coques=recherche.modele(c,centrale.CARTES)
    bord=recherche.terrain(np.zeros_like(haut),np.zeros_like(pied),coques,H)
    champ=recherche.terrain(haut,pied,coques,H)
    prioritaires=PI if famille=="pi" else HENGE
    cibles=grille(obs,prioritaires)
    for i,coque in enumerate(coques):
        coque=coque.translate([0,0,H if i!=2 else 0])
        surfaces=grille({"surface":(True,[coque])},["surface"])
        champ=np.minimum(champ,surfaces)
        obs[f"coque_{i}"]=(True,[coque])
    for obstacle in (controleur,ancre):
        cibles=centrale.ajouter_au_champ(cibles,obstacle)
    obs["Servo 2040 inclinee"]=(True,[controleur])
    obj=centrale.equipement(c,nom)
    pts=bas.etude.compacter(recherche.nuage(obj),2.6)
    centre=np.array(obj.bounding_box()).reshape(2,3).mean(0)
    def deficit(champ,coords,seuil):
        jeu=ndimage.map_coordinates(champ,coords,order=1,cval=-16,prefilter=False)
        d=np.maximum(seuil-jeu,0)
        return float(d.max()+np.mean(np.sort(d)[-max(1,len(d)//14):]))
    essais=candidats(nom,c,bord)
    def qualite(e):
        t=centrale.matrice(e[1])
        coords=((pts@t[:,:3].T+t[:,3]-recherche.ORIG)/recherche.PAS).T
        return deficit(champ,coords,4.)+2*deficit(cibles,coords,4.7)
    depart=[]
    for e in sorted(essais,key=qualite):
        mat=centrale.matrice(e[1])
        if any(np.linalg.norm(mat-b)<2 for b in depart): continue
        depart.append(mat)
        if len(depart)>=8:break
    poses=[]
    for mat in depart:
        pivot=mat[:,:3]@centre+mat[:,3]
        def place(x):
            r=Rotation.from_rotvec(np.radians(x[3:])).as_matrix()@mat[:,:3]
            return r,pivot+x[:3]-r@centre
        def cout(x):
            r,t=place(x)
            coords=((pts@r.T+t-recherche.ORIG)/recherche.PAS).T
            return deficit(champ,coords,4.)+2*deficit(cibles,coords,4.7)
        res=minimize(cout,np.zeros(6),method="Powell",bounds=[(-13,13)]*3+[(-30,30)]*3,
                     options=dict(maxiter=20,xtol=.05,ftol=.001))
        r,t=place(res.x)
        poses.append(dict(t=t.tolist(),q=Rotation.from_matrix(r).as_quat().tolist(),score_grille=float(res.fun)))
    rang=recherche.classer(obj,poses,H,obs)
    fils.enregistrer(OUT/f"{nom}_affine.json",[p for p,_ in rang])


def pivots():
    # Les six rotules supérieures ont le même nom de maillage dans le modèle.
    # Les associer à leur tige sur les géométries, avant de mesurer chaque rotule.
    dossier=OUT/"cycle-final"
    cycle=bas.charger(dossier)
    rs,ts=cycle.phases["repos"]
    def pose(g):
        return cycle.shapes[g].transform(np.c_[rs[0,g],ts[0,g]])
    billes=[g for g in cycle.geoms if cycle.names[g]=="xl_330/stewart_link_ball__2"]
    tiges=[bas.geom(cycle,"stewart_link_rod"+(f"_{i}" if i>1 else "")+"/stewart_link_rod") for i in range(1,7)]
    ecarts=np.array([[pose(t).min_gap(pose(b),50) for b in billes] for t in tiges])
    lignes,colonnes=linear_sum_assignment(ecarts)
    if len(billes)!=6 or not np.array_equal(colonnes,np.argmin(ecarts,axis=1)) or np.any(np.diff(np.sort(ecarts)[:,:2],axis=1)<1):
        raise ValueError(f"Association des rotules ambiguë : {ecarts}")
    pi=next(n for n in cycle.names.values() if n.startswith("pi-"))
    gabarit=bas.fixe(cycle,pi)
    mesures={}
    for i in (2,3):
        mesures[f"S{i+1}"]=cycle.measure(gabarit,[billes[colonnes[i]]],10.05)
    fils.enregistrer(dossier/"pivots.json",dict(association=colonnes.tolist(),distances_tige_bille_mm=ecarts.tolist(),cycle=mesures))


if __name__=="__main__":
    if "--12deg" in sys.argv:
        sys.argv.remove("--12deg")
        ANGLE=12
        OUT=OUT.with_name("inclinee-6-mm-12deg")
    OUT.mkdir(exist_ok=True)
    if sys.argv[1]=="cycle":
        associer()
    elif sys.argv[1]=="pivots":
        pivots()
    elif sys.argv[1]=="ancrage":
        associer(False)
        (OUT/"ancrage.json").write_bytes((OUT/"choix.json").read_bytes())
    elif sys.argv[1]=="affiner":
        for n in sys.argv[2:]:
            affiner(n)
    else:
        for nom in sys.argv[2:]:
            explorer(nom,int(sys.argv[1]))
