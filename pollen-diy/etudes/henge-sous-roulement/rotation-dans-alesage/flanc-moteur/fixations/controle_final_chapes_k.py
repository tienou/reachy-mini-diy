"""Contrôler la jupe corrigée, les chapes face au cou et le débattement des billes."""
import argparse
from itertools import combinations
import xml.etree.ElementTree as ET

import numpy as np

from base_etude import ROOT, sauver
from champ import CACHE
from controle_montage_pollen import mesurer, tester
from verifier import mj


def controle(tag, cou=False, incline=False, largeur=6., cale=1.):
    variante=("cou-incline-" if incline else "cou-" if cou else "jupe-")+tag
    scene = ET.parse(CACHE/(variante+".xml"))
    inc = scene.find("include")
    robot = ET.parse(CACHE/inc.get("file"))
    tete = robot.find(".//body[@name='xl_330']")
    if incline:
        import json
        from scipy.spatial.transform import Rotation
        sources = ROOT/"build/analyse-chapes-K"/tag
        axes = np.array(json.loads((sources/"axes-M3-inclines.json").read_bytes()))
        repere = tete.find("site[@name='head']")
        rot = Rotation.from_quat(np.roll(np.fromstring(repere.get("quat"),sep=" "),-1))
        def cylindre(parent,nom,centre,axe,debut,fin,rayon):
            pts=np.r_[centre+debut*axe,centre+fin*axe]/1000
            ET.SubElement(parent,"geom",{"name":nom,"class":"visual","type":"cylinder","mass":"0",
                        "fromto":" ".join(map(str,pts)),"size":str(rayon/1000)})
        for i in range(1,7):
            bras=robot.find(".//body[@name='dc15_a01_horn_dummy"+(f"_{i}" if i>1 else "")+"']")
            for el in list(bras.findall("geom")):
                if el.get("mesh")=="stewart_link_ball" or el.get("name","").endswith(("_vis_m3x14_5", "_ecrou_m3")):
                    bras.remove(el)
            bas=np.fromstring(bras.find("body").get("pos"),sep=" ")*1000
            pivot=tete.find(f"site[@name='closing_{i}_2']") if i<6 else tete.find("joint[@name='passive_7']")
            haut=np.fromstring(pivot.get("pos"),sep=" ")*1000
            for bout,parent,centre,axe,portee in (("bas",bras,bas,np.array([0,0,1.]),-5.1-bas[2]),
                                                 ("haut",tete,haut,rot.apply(axes[i-1]),-12.8)):
                prefixe=f"K_{i}_{bout}_"
                # Gabarits de contrôle d'un montage vissé. La largeur de bille est paramétrée.
                cylindre(parent,prefixe+"tete",centre,axe,largeur/2+cale,largeur/2+cale+1.7,2.85)
                cylindre(parent,prefixe+"cale",centre,axe,portee,-largeur/2,2.15)
                if cale>0: cylindre(parent,prefixe+"rondelle",centre,axe,largeur/2,largeur/2+cale,2.15)
                fond=-16 if bout=="haut" else -6.6-bas[2]
                cylindre(parent,prefixe+"ecrou",centre,axe,fond-2.4,fond,3.18)
        for el in list(tete.findall("geom[@mesh='stewart_link_ball__2']")):
            tete.remove(el)
        variante+=f"-bille-{largeur:g}-cale-{cale:g}"
    tete.find("geom[@mesh='neck_reference_3dprint']").set("name","cou_chapes")
    for n in ("head_back_3dprint","head_front_3dprint"):
        tete.find(f"geom[@mesh='{n}']").set("name",n)
    robot.write(CACHE/("controle-"+variante+"-robot.xml"),encoding="utf-8")
    inc.set("file","controle-"+variante+"-robot.xml")
    chemin = CACHE/("controle-"+variante+".xml")
    scene.write(chemin,encoding="utf-8")
    dossier = ROOT/"build/analyse-chapes-K"/("controle-"+variante)
    segments = [f"bielle_{i}_{k}" for i in range(1,7) for k in ("bas","tige","haut")]
    bras = [f"S{i}_adaptateur" for i in range(1,7)]
    fixes = ["couvercle_etage","fil_option_dht22","makermind","servo2040_cablee","pi-axial","henge",
             "henge_connectique","HP-support","Pi-support","Servo-support","plateau_rotation_modifie",
             "bearing_6012zz","DHT22","LD2450","Pi-vis","HP-vis","Servo-vis","HP-clips",
             *[f"mg90s_stewart_{i}" for i in range(1,7)]]
    tester(dossier,scene_preparee=(chemin, segments))
    paires = [("bras-oeil",s,b) for s in segments for b in bras]
    paires += [("empilage",s,b) for s in segments+bras for b in fixes]
    paires += [("branches",a,b) for a,b in combinations(segments,2) if a.split("_")[1] != b.split("_")[1]]
    paires += [("bras-bras",a,b) for a,b in combinations(bras,2)]
    paires += [("tete",s,n) for s in segments+bras for n in ("cou_chapes","head_back_3dprint","head_front_3dprint","selle_bride","chapeau_bride","vis_bride")]
    if incline:
        materiel=[el.get("name") for el in robot.findall(".//geom") if el.get("name","").startswith("K_")]
        for nom in materiel:
            _,n,bout,type_piece=nom.split("_")
            for s in segments:
                propre=s==f"bielle_{n}_{bout}"
                if not propre or type_piece=="tete":
                    paires.append(("tete-vis-propre" if propre else "visserie-branches",s,nom))
            for b in fixes+bras:
                if b!=f"S{n}_adaptateur" or bout!="bas":paires.append(("visserie-empilage",nom,b))
        paires.extend(("visserie-voisine",a,b) for a,b in combinations(materiel,2) if a.split("_")[1]!=b.split("_")[1])
        paires.extend(("electronique-tete",s,n) for s in segments for n in
                     ("ov4689_camera","flex_circular4","nappe_flex","antenne_nfc","cassette_nfc","lecteur_pn532","coaxial_nfc","liaison_grove_nfc"))
    m=mj.MjModel.from_xml_path(str(chemin));d=mj.MjData(m)
    angles={}
    for phase,poses in np.load(dossier/"poses.npz").items():
        maxi=np.zeros((6,2))
        for q in poses:
            d.qpos[:]=q
            mj.mj_kinematics(m,d)
            hauts=np.array([d.site(f"closing_{i}_2").xpos for i in range(1,6)]+[d.joint("passive_7").xanchor])
            bas=np.array([d.joint(f"passive_{i}").xanchor for i in range(1,7)])
            milieu=(hauts[: :2]+hauts[1::2])/2
            # Les perçages de la pièce de cou sont radiaux dans le plan tête.
            centre=d.site("head").xpos
            axes_haut=np.repeat(milieu-centre,2,axis=0)
            axes_haut/=np.linalg.norm(axes_haut,axis=1)[:,None]
            if incline:
                axes_haut=axes @ d.site("head").xmat.reshape(3,3).T
            axes_bas=np.array([d.body("dc15_a01_horn_dummy"+(f"_{i}" if i>1 else "")).xmat.reshape(3,3)[:,2] for i in range(1,7)])
            axe=hauts-bas
            axe/=np.linalg.norm(axe,axis=1)[:,None]
            for j,axes_billes in enumerate((axes_bas,axes_haut)):
                maxi[:,j]=np.maximum(maxi[:,j],np.degrees(np.arcsin(np.clip(abs((axe*axes_billes).sum(1)),0,1))))
        angles[phase]=maxi.round(3).tolist()
    sauver(dossier/"inclinaisons.json", angles)
    mesurer(chemin,segments,dossier,paires=paires)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("tag")
    cli.add_argument("--cou",action="store_true")
    cli.add_argument("--incline",action="store_true")
    cli.add_argument("--largeur-bille",type=float,default=6)
    cli.add_argument("--cale",type=float,default=1)
    args=cli.parse_args()
    controle(args.tag,args.cou,args.incline,args.largeur_bille,args.cale)
