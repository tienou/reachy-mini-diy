"""Implantation conjointe sur le corps +5 mm, plateau et roulement en place."""
import json
import os
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET

import numpy as np
from scipy import ndimage
from scipy.spatial.transform import Rotation

import orienter_fiches_pi as fils
from orienter_fiches_pi import bas, recherche

OUT = recherche.OUT / "servo-inclinee"
CARTES = bas.etude.ref.CARTE
HAUSSE = 5
CONFIGS = {"pi-gauche": (-2,0), "pi-droite": (2,0), "pi-dessus": (1,1),
           "pi-dessous": (-1,-1), "henge-avant": (1,), "henge-arriere": (-1,)}


def lire(nom):
    return json.loads((OUT/nom).read_bytes())


def equipement(c, nom):
    if nom=="servo":
        return bas.union(bas.fixe(c,n).translate([0,0,HAUSSE]) for n in CARTES)
    if nom=="henge-axial":
        return recherche.implantables(c)["Henge"]
    if nom.startswith("pi"):
        return fils.pi_equipe(c,*CONFIGS[nom])
    return fils.henge_equipe(c,*CONFIGS[nom])


def matrice(p):
    return np.c_[Rotation.from_quat(p["q"]).as_matrix(),p["t"]]


def inclinaisons(champ,obj):
    centre=np.array(bas.etude.lire("classement-baie.json")[0]["centre"])+[0,0,HAUSSE]
    points=bas.etude.compacter(recherche.nuage(obj),3.3)-centre
    candidats=[]
    for axe in range(0,360,30):
        direction=np.r_[np.cos(np.radians(axe)),np.sin(np.radians(axe)),0]
        for angle in (3,6,10,15,20,30,40,55,70,85):
            rot=Rotation.from_rotvec(direction*np.radians(angle))
            pts=rot.apply(points)+centre
            meilleur=None
            for dx,dy in ((0,0),(4,0),(-4,0),(0,4),(0,-4)):
                for dz in (-3,0,3):
                    delta=np.array([dx,dy,dz])
                    coords=((pts+delta-recherche.ORIG)/recherche.PAS).T
                    d=ndimage.map_coordinates(champ,coords,order=1,cval=-16,prefilter=False)
                    manque=np.maximum(3.9-d,0)
                    score=float(.5*manque.max()+np.mean(np.sort(manque)[-max(1,len(d)//14):]))
                    if meilleur is None or score<meilleur["score_grille"]:
                        meilleur=dict(t=(centre+delta-rot.apply(centre)).tolist(),q=rot.as_quat().tolist(),
                                      angle=angle,axe=axe,delta=delta.tolist(),score_grille=score)
            candidats.append(meilleur)
    return candidats


def candidats(nom):
    c=bas.charger(bas.SOURCE)
    haut,pied,obs,coques=recherche.modele(c,CARTES)
    champ=recherche.terrain(haut,pied,coques,HAUSSE)
    obj=equipement(c,nom)
    if nom=="servo":
        poses=inclinaisons(champ,obj)
    else:
        poses=recherche.chercher(champ,obj)
        if nom.startswith("henge"):
            # Centre du boîtier à 95 mm du sol au plus (ancien essai à ~113 mm).
            poses=[p for p in poses if p["t"][2]<=95]
    rang=recherche.classer(obj,poses,HAUSSE,obs)
    fils.enregistrer(OUT/f"{nom}.json",[p for p,_ in rang])


def paires(c):
    """Les trois distances entre équipements sont mesurées sur les solides."""
    groupes={}
    coques=[bas.fixe(c,n) for n in (bas.COQUE,bas.etude.ref.COQUE,"body_foot_3dprint/body_foot_3dprint")]
    vide=np.zeros(recherche.DIM,bool)
    bord=recherche.terrain(vide,vide,coques,HAUSSE)
    surfaces={}
    def noter_bord(n,p,obj):
        if n not in surfaces:
            surfaces[n]=recherche.P.nuage(obj,1.2)
        t=matrice(p)
        pts=surfaces[n]@t[:,:3].T+t[:,3]
        d=ndimage.map_coordinates(bord,((pts-recherche.ORIG)/recherche.PAS).T,order=1,cval=-16.,prefilter=False)
        manque=max(0.,3.03-float(d.min()))
        p["jeu_enveloppe_grille_mm"]=round(float(d.min()),2)
        p["score"]=max(p["score"],manque)
    for nom in ("servo",*CONFIGS,"henge-axial"):
        obj=equipement(c,nom)
        groupe=groupes.setdefault(nom.split("-")[0],[])
        for p in lire(nom+".json"):
            noter_bord(nom,p,obj)
            groupe.append((nom,p,obj.transform(matrice(p))))
    def distances(a,b):
        bounds=np.array([v[2].bounding_box() for v in b])
        d=np.full((len(a),len(b)),4.)
        for i,(_,_,obj) in enumerate(a):
            bb=np.array(obj.bounding_box())
            delta=np.maximum(0,np.maximum(bounds[:,:3]-bb[3:],bb[:3]-bounds[:,3:]))
            for j in np.flatnonzero(np.linalg.norm(delta,axis=1)<4.):
                d[i,j]=obj.min_gap(b[j][2],4.)
        return d
    s,p,h=(groupes[n] for n in ("servo","pi","henge"))
    cache=OUT/"distances.npz"
    sources=[OUT/(n+".json") for n in ("servo",*CONFIGS,"henge-axial")]
    if cache.exists() and all(src.stat().st_mtime_ns<cache.stat().st_mtime_ns for src in sources):
        with np.load(cache) as archive:
            sp,sh,ph=(archive[n] for n in ("sp","sh","ph"))
    else:
        sp,sh,ph=distances(s,p),distances(s,h),distances(p,h)
        np.savez(cache,sp=sp,sh=sh,ph=ph)
    # Priorité aux trois millimètres ENTRE les équipements. À égalité,
    # retenir la configuration avec le moins d'interférences avec le mécanisme.
    libre=(sp[:,:,None]>=3.03)&(sh[:,None,:]>=3.03)&(ph[None,:,:]>=3.03)
    scores=[np.array([o[1]["score"] for o in g]).reshape(shape)
            for g,shape in ((s,(-1,1,1)),(p,(1,-1,1)),(h,(1,1,-1)))]
    cout=np.maximum(np.maximum(scores[0],scores[1]),scores[2])+.25*sum(scores)
    if libre.any():
        cout=np.where(libre,cout,np.inf)
    else:
        cout+=10*(np.maximum(3.03-sp,0)[:,:,None]+np.maximum(3.03-sh,0)[:,None,:]+np.maximum(3.03-ph,0)[None,:,:])
    i,j,k=np.unravel_index(cout.argmin(),cout.shape)
    triple=(s[i],p[j],h[k])
    jeux=(sp[i,j],sh[i,k],ph[j,k])
    def cle(details, distances):
        manque=max(0.,3.03-min(distances))
        return (manque>0,manque,max(p["score"] for p in details)+.25*sum(p["score"] for p in details))
    reference=cle([o[1] for o in triple],jeux)
    ajustes=0
    for path in sorted(OUT.glob("trio-*.json")):
        for ligne in lire(path.name):
            ajustes+=1
            for n,p in zip(ligne["noms"],ligne["poses"]):
                noter_bord(n,p,equipement(c,n) if n not in surfaces else None)
            rang=cle(ligne["poses"],ligne["jeux"])
            if rang<reference:
                reference=rang
                triple=[(n,p,equipement(c,n).transform(matrice(p))) for n,p in zip(ligne["noms"],ligne["poses"])]
                jeux=ligne["jeux"]
    return triple,dict(servo_pi=float(jeux[0]),servo_henge=float(jeux[1]),pi_henge=float(jeux[2]),
                       configurations=int(cout.size),mutuellement_espacees=int(libre.sum()),trios_ajustes=ajustes)


def cycle(selection=None,intervalles=None,hauteur=HAUSSE,destination=OUT,controles_cibles=None,
          remplacer=(),fil_dht=None,preparer_seulement=False):
    c=bas.charger(bas.SOURCE)
    if selection is None:
        selection,intervalles=paires(c)
    source=recherche.OUT/f"cycle-{hauteur}"
    xml=ET.parse(source/"robot.xml")
    donneur=bas.etude.ref.base.mono.CAO.parent/"build"/"variante-46-pleine"
    for a in xml.findall("./asset/*[@file]"):
        chemin=source/a.get("file")
        remplacement=donneur/chemin.name
        if remplacement.is_file() and any(k in chemin.name for k in ("body_turning","fusible","bride-cartouche")):
            chemin=remplacement
        a.set("file",Path(os.path.relpath(chemin,destination)).as_posix())
    torse=xml.find(".//body[@name='body_down_3dprint']")
    for g in list(torse.findall("geom")):
        if g.get("name") in {*CARTES,*bas.PI,*bas.HENGE,*bas.SUPPORTS,*remplacer}:
            torse.remove(g)
    base=bas.charger(source)
    data=bas.mj.MjData(base.m)
    bas.mj.mj_forward(base.m,data)
    corps=data.body("body_down_3dprint")
    inv=corps.xmat.reshape(3,3).T
    local=np.c_[inv,-inv@(corps.xpos*1000)]
    noms_geoms={}
    for nom,pose,obj in selection:
        pieces={nom:obj}
        if nom=="servo":
            pieces={"servo2040_cablee":obj}
        elif nom.startswith("henge"):
            boitier=bas.normaliser(c,("henge",),"henge",np.zeros(3))["henge"].transform(matrice(pose))
            pieces={"henge":boitier,"henge_connectique":obj-boitier}
        noms_geoms[nom]=list(pieces)
        for repere,solide in pieces.items():
            mesh="etude_inclinaison_"+repere
            bas.exporter(destination/(mesh+".stl"),solide.transform(local))
            ET.SubElement(xml.find("asset"),"mesh",name=mesh,file=mesh+".stl",scale=".001 .001 .001")
            ET.SubElement(torse,"geom",name=repere,type="mesh",mesh=mesh,group="1",mass="0",contype="0",conaffinity="0")
    if fil_dht is not None:
        from fil_huit_mm import monter_fil, troncon, cordon, FIL
        monter_fil(xml,destination,fil_dht,base.m)
    xml.write(destination/"robot.xml",encoding="utf-8")
    shutil.copyfile(source/"scene.xml",destination/"scene.xml")
    if preparer_seulement:
        # Les géométries d'étude sont rigides, de masse nulle et hors du solveur de contact.
        # Ces poses servent à la recherche de passage ; le contrôle final rejoue la scène.
        shutil.copyfile(source/"cycle-essai.npz",destination/"cycle-essai.npz")
        return
    poses,rest,result=[],[],{}
    bas.verifier(poses,True,str((destination/"scene.xml").resolve()),result,rest,pose_video=True)
    i,j=result["debut_descente"],result["debut_reveil"]
    np.savez(destination/"cycle-essai.npz",descente=poses[i:j],repos=rest,reveil=poses[j:])
    controle=bas.charger(destination)
    if remplacer:
        # Conserver chaque minimum pour les six rotules portant le même nom de mesh.
        for g in controle.geoms:
            if controle.names[g]=="xl_330/stewart_link_ball__2":
                controle.names[g]+=f"_geom_{g}"
    exclure={n for liste in noms_geoms.values() for n in liste}
    obs=[g for g in controle.geoms if controle.names[g] not in exclure]
    result["entre_equipements_mm_plafond_4"]=intervalles
    result["position"]={}
    for nom,p,obj in selection:
        relu=bas.union(bas.fixe(controle,repere) for repere in noms_geoms[nom])
        if not np.allclose(relu.bounding_box(),obj.bounding_box(),atol=.03):
            raise RuntimeError(f"Repère incorrect : {nom}")
        result["position"][nom]=dict(pose=p,cycle=controle.measure(obj,obs,3.05))
        if controles_cibles and nom in controles_cibles:
            cibles=controles_cibles[nom]
            ids=[g for g in obs if controle.names[g] in cibles]
            if {controle.names[g] for g in ids}!=set(cibles):
                raise ValueError(f"Géométries cibles manquantes pour {nom}")
            result["position"][nom]["cibles_10_mm"]=controle.measure(obj,ids,10.05)
        if fil_dht is not None and nom==fil_dht["pi"]:
            # Le cordon se branche sur le Pi. Mesurer sa partie libre contre le Pi
            # à partir de la sortie du connecteur, comme dans le contrôle du faisceau.
            pts=np.array(fil_dht["points_avec_extremites_mm"])
            libre=cordon(troncon(pts,7,fil_dht["longueur_mm"]),fil_dht["rayon_enveloppe_mm"])
            pi_id=next(g for g in controle.geoms if controle.names[g]==nom)
            for cle,seuil in (("cycle",3.05),("cibles_10_mm",10.05)):
                if cle not in result["position"][nom]:
                    continue
                releve=controle.measure(libre,[pi_id],seuil)
                for phase,lignes in result["position"][nom][cle].items():
                    lignes.pop(FIL,None)
                    if nom in releve[phase]:
                        lignes[FIL]=releve[phase][nom]
    fils.enregistrer(destination/"resultat.json",result)


def chercher_pi_avec_cartes_en_place(pi):
    """Rechercher le Pi directement dans le volume laissé par deux cartes installées."""
    c=bas.charger(bas.SOURCE)
    haut,pied,obs,coques=recherche.modele(c,CARTES)
    champ=recherche.terrain(haut,pied,coques,HAUSSE)
    candidats=[]
    servo=equipement(c,"servo")
    plaques={}
    for n in ("henge-avant","henge-arriere","henge-axial"):
        piece=equipement(c,n)
        plaques[n]=[(p,piece.transform(matrice(p))) for p in lire(n+".json") if p["score"]<3]
    for ss in lire("servo.json"):
        if ss["score"]>3:continue
        s=servo.transform(matrice(ss))
        for n in ("henge-avant","henge-arriere","henge-axial"):
            for h in plaques[n]:
                hp,hobj=h
                gap=s.min_gap(hobj,4)
                candidats.append((max(0,3.03-gap),ss["score"]+hp["score"],ss,n,hp,s,hobj))
    candidats.sort(key=lambda t:(t[0],t[1],t[4]["t"][2]))
    sortie=[]; explores=[]
    for manque,score,ss,n,hp,s,henge in candidats:
        cle=np.array(hp["t"])
        if any(np.linalg.norm(cle-v)<12 for v in explores):continue
        explores.append(cle)
        grille=np.zeros(recherche.DIM,bool)
        for obj in (s,henge):
            ids=np.rint((recherche.nuage(obj)-recherche.ORIG)/recherche.PAS).astype(int)
            ids=ids[((ids>=0)&(ids<recherche.DIM)).all(1)]
            grille[tuple(ids.T)]=1
        d=recherche.PAS*(ndimage.distance_transform_edt(~grille)-ndimage.distance_transform_edt(grille))
        obj=equipement(c,pi)
        poses=recherche.chercher(np.minimum(champ,d).astype("float32"),obj)
        for p,forme in recherche.classer(obj,poses,HAUSSE,obs):
            jeux=[s.min_gap(forme,4.),s.min_gap(henge,4.),forme.min_gap(henge,4.)]
            sortie.append(dict(noms=["servo",pi,n],poses=[ss,p,hp],jeux=jeux))
        if len(explores)>=2:break
    fils.enregistrer(OUT/f"trio-en-place-{pi}.json",sortie)


def ajouter_au_champ(champ,obj):
    grille=np.zeros(recherche.DIM,bool)
    ix=np.rint((recherche.nuage(obj)-recherche.ORIG)/recherche.PAS).astype(int)
    ix=ix[((ix>=0)&(ix<recherche.DIM)).all(1)]
    grille[tuple(ix.T)]=1
    dist=recherche.PAS*(ndimage.distance_transform_edt(~grille)-ndimage.distance_transform_edt(grille))
    return np.minimum(champ,dist).astype("float32")


def placement_successif(axe,pi,henge,pi_en_premier=False):
    c=bas.charger(bas.SOURCE)
    haut,pied,obs,coques=recherche.modele(c,CARTES)
    champ=recherche.terrain(haut,pied,coques,HAUSSE)
    ss=max((p for p in lire("servo.json") if p["score"]==0 and p["axe"]==axe),key=lambda p:p["angle"])
    s=equipement(c,"servo").transform(matrice(ss))
    champ=ajouter_au_champ(champ,s)
    premier,dernier=(pi,henge) if pi_en_premier else (henge,pi)
    gabarit=equipement(c,premier)
    poses=[p for p in recherche.chercher(champ,gabarit) if premier==pi or p["t"][2]<=95]
    hs=recherche.classer(gabarit,poses,HAUSSE,obs)
    # Une collision profonde et un contact tangent donnent tous deux une
    # distance nulle ; le volume de recouvrement les distingue.
    def manque(a,b):
        jeu=a.min_gap(b,4.)
        return max(0,3.03-jeu)+(abs((a^b).volume())**(1/3) if jeu==0 else 0)
    hp,hobj=min(hs,key=lambda t:max(t[0]["score"],manque(t[1],s))+.4*manque(t[1],s))
    obj=equipement(c,dernier)
    poses=recherche.chercher(ajouter_au_champ(champ,hobj),obj)
    sorties=[]
    poses=[p for p in poses if dernier==pi or p["t"][2]<=95]
    for p,forme in recherche.classer(obj,poses,HAUSSE,obs):
        pp,ph=(hp,p) if pi_en_premier else (p,hp)
        obj_pi,obj_h=(hobj,forme) if pi_en_premier else (forme,hobj)
        jeux=[s.min_gap(obj_pi,4.),s.min_gap(obj_h,4.),obj_pi.min_gap(obj_h,4.)]
        sorties.append(dict(noms=["servo",pi,henge],poses=[ss,pp,ph],jeux=jeux))
    fils.enregistrer(OUT/f"trio-successif-{axe}-{pi}-{premier}.json",sorties)


if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    for nom in sys.argv[1:]:
        if nom.startswith(("successif:","pi-premier:")):
            ordre,axe,pi,h=nom.split(":")
            placement_successif(int(axe),pi,h,pi_en_premier=ordre=="pi-premier")
        elif nom.startswith("placer:"):
            chercher_pi_avec_cartes_en_place(nom.split(":")[1])
        elif nom=="cycle":
            cycle()
        else:
            candidats(nom)
