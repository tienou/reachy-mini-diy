"""Rechercher une autre implantation de la Servo 2040 dans le corps Pollen."""
import json
import os
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from scipy import ndimage, optimize, signal
from scipy.spatial.transform import Rotation

import profil_s1 as ref
from cao import exporter, union
from verifier import verifier

OUT = ref.OUT.parent / "reimplantation-servo"
PAS = ref.base.mono.STEP
ORIGINE = ref.base.mono.ORIGINE


def ecrire(nom, valeur):
    (OUT/nom).write_text(json.dumps(valeur, indent=2, ensure_ascii=False)+"\n", encoding="utf8")


def lire(nom):
    return json.loads((OUT/nom).read_bytes())


def compacter(points, pas):
    _, indices = np.unique(np.rint(points/pas), axis=0, return_index=True)
    return points[indices]


AMOVIBLES={"hp_5w_gabarit","bague_hp_essai","contreplaque_henge_servo","platine_henge_servo"}
BAIE=AMOVIBLES | {"henge","henge_connectique","pi4_ports","pi4_fiches","pi4_usbc","pi4_gpio",
                   "pi4_composants","pi4_pcb","fil_option_dht22"}


def suffixe(mode):
    return "-baie" if mode=="baie" else "-libre" if mode else ""


def a_deplacer(mode):
    return BAIE if mode=="baie" else AMOVIBLES if mode else set()


def terrain(c, liberer_hp=False):
    with np.load(ref.base.REF/"champs.npz") as ancien:
        occ = ancien["exterieur"].copy()
    for g in c.geoms:
        if c.names[g] in ref.CARTE or c.names[g] in a_deplacer(liberer_hp):
            continue
        forme = c.shapes[g]
        pts = ref.base.precedent.nuage(forme, 1.25)
        if "3dprint" not in c.names[g]:
            pts = np.vstack([pts, ref.base.precedent.interieur(forme)])
        for rs, ts in c.phases.values():
            mobile = np.ptp(ts[:,g], axis=0).max()>.01 or np.ptp(rs[:,g], axis=0).max()>.0001
            frames = np.linspace(0,len(ts)-1,37,dtype=int) if mobile else [0]
            for i in frames:
                idx = np.rint((pts@rs[i,g].T+ts[i,g]-ORIGINE)/PAS).astype(int)
                idx = idx[((idx>=0)&(idx<occ.shape)).all(1)]
                occ[tuple(idx.T)] = True
            if not mobile:
                break
    # Les anciens départs servo sont à recâbler. Les autres câbles sont
    # vérifiés à la réception si les pièces rigides passent déjà le cycle.
    field=(ndimage.distance_transform_edt(~occ)-ndimage.distance_transform_edt(occ))*PAS
    np.save(OUT/("terrain"+suffixe(liberer_hp)+".npy"),field.astype("float32"))


def chercher(c, liberer_hp=False, piece=None, variante=""):
    spec=ref.base.lire("choix.json")
    nom_etude=variante or suffixe(liberer_hp)
    field=np.load(OUT/("terrain"+nom_etude+".npy"))
    coarse=field[::2,::2,::2]
    regions=[]
    xyz=np.moveaxis(np.indices(coarse.shape),0,-1)*2*PAS+ORIGINE
    for bas,haut in ((8,48),(48,97),(97,145)):
        for sx,sy in ((1,1),(-1,1),(-1,-1),(1,-1)):
            regions.append((xyz[...,2]>=bas)&(xyz[...,2]<haut)&(sx*xyz[...,0]>=0)&(sy*xyz[...,1]>=0))
    # Rotations du cube et échantillon reproductible sur toute la sphère.
    orientations=list(Rotation.create_group("O"))
    orientations+=list(Rotation.random(336 if liberer_hp else 168,random_state=20261209 if liberer_hp else 20261208))
    essais=[]
    for sens in ((-1,1) if piece is None else (0,)):
        if piece is None:
            formes=ref.base.materiel(c,spec["canaux"],sens,spec["courbe"])
            objet=union(formes.values())
        else:
            objet=piece
        points=ref.base.mono.occ_points(objet)
        centre=(points.max(0)+points.min(0))/2
        pts=compacter(points-centre,2)
        seeds=[(np.inf,None)]*len(regions)
        for rot in orientations:
            offs=np.unique(np.rint(pts@rot.as_matrix().T/(2*PAS)).astype(int),axis=0)
            rad=np.max(abs(offs),axis=0)
            noyau=np.zeros(2*rad+1,dtype="float32")
            noyau[tuple((offs+rad).T)]=1
            pad=tuple((int(r),int(r)) for r in rad)
            cout=signal.correlate(np.pad(np.maximum(4-coarse,0)**2,pad,constant_values=144),
                                  noyau,method="fft",mode="valid")/len(offs)
            for k,zone in enumerate(regions):
                ix=np.unravel_index(np.argmin(np.where(zone,cout,np.inf)),cout.shape)
                score=cout[ix]
                if score<seeds[k][0]:
                    seeds[k]=(score,(xyz[ix],rot))
        fpts=compacter(points-centre,2.7)
        for zone,(_, (p,r)) in enumerate(seeds):
            def trans(x):
                return (Rotation.from_rotvec(np.radians(x[3:]))*r).as_matrix(),p+x[:3]
            def perte(x):
                rot,t=trans(x)
                d=ndimage.map_coordinates(field,((fpts@rot.T+t-ORIGINE)/PAS).T,order=1,mode="constant",cval=-14)
                manque=np.maximum(3.9-d,0)
                return float(.48*manque.max()+np.mean(np.sort(manque)[-max(1,len(d)//16):]))
            res=optimize.minimize(perte,np.zeros(6),method="Powell",bounds=[(-13,13)]*3+[(-27,27)]*3,
                                  options=dict(maxiter=14,xtol=.05,ftol=.001))
            rot,t=trans(res.x)
            essais.append(dict(cout=res.fun,sens=sens,zone=zone,centre=(t-rot@centre).tolist(),
                               q=Rotation.from_matrix(rot).as_quat().tolist()))
        ecrire("candidats"+nom_etude+".json",sorted(essais,key=lambda v:v["cout"]))


def installation(c, essai):
    spec=ref.base.lire("choix.json")
    formes=ref.base.materiel(c,spec["canaux"],essai["sens"],spec["courbe"])
    t=np.c_[Rotation.from_quat(essai["q"]).as_matrix(),essai["centre"]]
    noms={"goobay":"fiche_usb_servo","cadre":"cadre_carte_essai"}
    return {noms.get(k,k):v.transform(t) for k,v in formes.items()}


def classer(c,liberer_hp=False):
    classement=[]
    poses={}
    for g in c.geoms:
        if c.names[g] in ref.CARTE: continue
        poses[g]=[]
        for ph,(rs,ts) in c.phases.items():
            mobile=np.ptp(ts[:,g],axis=0).max()>.01 or np.ptp(rs[:,g],axis=0).max()>.0001
            frames=np.linspace(0,len(ts)-1,7,dtype=int) if mobile else [0]
            poses[g].extend(c.shapes[g].transform(np.c_[rs[i,g],ts[i,g]]) for i in frames)
            if not mobile: break
    for essai in lire("candidats"+suffixe(liberer_hp)+".json"):
        equip=union(installation(c,essai).values())
        box=np.array(equip.bounding_box())
        conflits={}
        for g, sequence in poses.items():
            for o in sequence:
                bb=np.array(o.bounding_box())
                if np.any(np.maximum(bb[:3]-box[3:],box[:3]-bb[3:])>3.1): continue
                gap=equip.min_gap(o,3.1)
                if gap>=3.03: continue
                vol=abs((equip^o).volume()) if gap<.00001 else 0
                nom=c.names[g]
                conflits[nom]=max(conflits.get(nom,0),3.03-gap+vol**(1/3))
        limites=[d for n,d in conflits.items() if n not in a_deplacer(liberer_hp)]
        classement.append(dict(**essai,score=max(limites,default=0)+.12*sum(limites),conflits=conflits))
    ecrire("classement"+suffixe(liberer_hp)+".json",sorted(classement,key=lambda v:v["score"]))


def cycle(c, choix, destination=OUT):
    destination.mkdir(exist_ok=True)
    formes=installation(c,choix)
    d=ref.mj.MjData(c.m)
    ref.mj.mj_forward(c.m,d)
    torse=d.body("body_down_3dprint")
    inv=torse.xmat.reshape(3,3).T
    vers_corps=np.c_[inv,-inv@(torse.xpos*1000)]
    xml=ET.parse(ref.OUT/"robot.xml")
    remplace={xml.find(".//geom[@name='"+n+"']").get("mesh"):n for n in formes}
    for a in xml.findall("./asset/*[@file]"):
        n=remplace.get(a.get("name"))
        if n:
            exporter(destination/(n+".stl"),formes[n].transform(vers_corps))
            a.set("file",n+".stl")
        else:
            a.set("file",Path(os.path.relpath(ref.OUT/a.get("file"),destination)).as_posix())
    xml.write(destination/"robot.xml",encoding="utf-8")
    shutil.copyfile(ref.OUT/"scene.xml",destination/"scene.xml")
    poses,repos,bilan=[],[],{}
    verifier(poses,True,str((destination/"scene.xml").resolve()),bilan,repos,pose_video=True)
    i,j=bilan["debut_descente"],bilan["debut_reveil"]
    np.savez(destination/"cycle-essai.npz",descente=poses[i:j],repos=repos,reveil=poses[j:])
    (destination/"cycle.json").write_text(json.dumps(bilan,indent=2),encoding="utf8")
    nouveau=ref.charger(destination)
    for n,forme in formes.items():
        if not np.allclose(ref.fixe(nouveau,n).bounding_box(),forme.bounding_box(),atol=.015):
            raise ValueError(f"Repère incorrect pour {n}")
    equipe=union(ref.fixe(nouveau,n) for n in formes)
    obstacles=[g for g in nouveau.geoms if nouveau.names[g] not in ref.CARTE]
    (destination/"jeux.json").write_text(json.dumps(nouveau.measure(equipe,obstacles,3.1),indent=2),encoding="utf8")
    if destination!=OUT:
        suivis=[g for g in obstacles if nouveau.names[g] in (ref.COQUE,"fil_option_dht22","hp_5w_gabarit",
                "bague_hp_essai","mg90s_stewart_1","S1_adaptateur","S1_fixations_m2","stewart_link_rod/stewart_link_rod")]
        (destination/"marges.json").write_text(json.dumps(nouveau.measure(equipe,suivis,20.),indent=2),encoding="utf8")


def diagnostic(choix):
    """Isoler le circuit physique, le harnais et le bâti des réservations."""
    c=ref.charger(OUT)
    circuit=ref.boite([-31,-21,0],[31,21,1.6])
    for x,y in ref.base.precedent.TROUS:
        circuit-=ref.cyl(x,y,1.35,-1,3)
    circuit=circuit.transform(np.c_[Rotation.from_quat(choix["q"]).as_matrix(),choix["centre"]])
    materiel={n:ref.fixe(c,n) for n in ref.CARTE}
    materiel["circuit_nu"]=circuit
    limites={ref.COQUE,"mg90s_stewart_1","contreplaque_henge_servo","platine_henge_servo",
             "fil_option_dht22","hp_5w_gabarit","bague_hp_essai","S1_adaptateur","S1_fixations_m2",
             "stewart_link_rod/stewart_link_rod"}
    obs=[g for g in c.geoms if c.names[g] in limites]
    rapport={n:c.measure(piece,obs,5.) for n,piece in materiel.items()}
    ecrire("detail-carte.json",rapport)


def deplacer_pi(c):
    """Conserver la Servo centrale et rechercher le Pi avant de refaire les platines."""
    spec=lire("classement-baie.json")[0]
    servo=union(installation(c,spec).values())
    pi=union(ref.fixe(c,n) for n in BAIE if n.startswith("pi4_"))
    terrain_libre=np.load(OUT/"terrain-baie.npy")
    occ=ref.base.mono.grille_solide(servo,terrain_libre.shape)
    champ=np.minimum(terrain_libre,PAS*(ndimage.distance_transform_edt(~occ)-ndimage.distance_transform_edt(occ)))
    np.save(OUT/"terrain-pi.npy",champ)
    chercher(c,True,pi,"-pi")
    # Présélection des matrices puis balayage de la meilleure sur le cycle.
    # C'est un essai favorable au Pi, HP et Henge pourront demander encore plus de place.
    obs=[g for g in c.geoms if c.names[g] not in BAIE and c.names[g] not in ref.CARTE]
    rang=[]
    for essai in lire("candidats-pi.json"):
        t=np.c_[Rotation.from_quat(essai["q"]).as_matrix(),essai["centre"]]
        pose=pi.transform(t)
        conflits={}
        def noter(n,o):
            gap=pose.min_gap(o,3.04)
            if gap<3.03:
                conflits[n]=max(conflits.get(n,0),3.03-gap+(abs((pose^o).volume())**(1/3) if gap==0 else 0))
        noter("Servo 2040 centrale",servo)
        lim=np.array(pose.bounding_box())
        for g in obs:
            rs,ts=c.phases["descente"]
            frames=np.linspace(0,len(ts)-1,7,dtype=int) if np.ptp(ts[:,g],0).max()>.01 or np.ptp(rs[:,g],0).max()>.0001 else [0]
            for i in frames:
                o=c.shapes[g].transform(np.c_[rs[i,g],ts[i,g]])
                b=np.asarray(o.bounding_box())
                if np.any(np.maximum(b[:3]-lim[3:],lim[:3]-b[3:])>3.04): continue
                noter(c.names[g],o)
        rang.append(dict(**essai,score=max(conflits.values(),default=0)+.12*sum(conflits.values()),conflits=conflits))
    rang.sort(key=lambda r:r["score"])
    ecrire("classement-pi.json",rang)
    choix=rang[0]
    pose=pi.transform(np.c_[Rotation.from_quat(choix["q"]).as_matrix(),choix["centre"]])
    ecrire("jeux-pi.json",dict(servo_mm=pose.min_gap(servo,30),obstacles=c.measure(pose,obs,3.1)))


if __name__=="__main__":
    import sys
    OUT.mkdir(exist_ok=True)
    c=ref.charger(ref.OUT)
    for etape in sys.argv[1:]:
        print(etape,flush=True)
        if etape=="terrain": terrain(c)
        elif etape=="chercher": chercher(c)
        elif etape=="classer": classer(c)
        elif etape=="cycle": cycle(c,lire("classement.json")[0])
        elif etape=="cycle-baie": cycle(c,lire("classement-baie.json")[0],OUT/"centre")
        elif etape=="detail": diagnostic(lire("classement.json")[0])
        elif etape=="pi": deplacer_pi(c)
        elif etape=="liberer":
            terrain(c,True)
            chercher(c,True)
            classer(c,True)
        elif etape=="baie":
            terrain(c,"baie")
            chercher(c,"baie")
            classer(c,"baie")
        else: raise ValueError(etape)
