"""Poser les rubans contrôlés sur le modèle de l'Atelier AliExpress K."""
from pathlib import Path
import json
from shutil import copyfile
import sys
import xml.etree.ElementTree as ET
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
CAD=ROOT/"pollen-diy"
sys.path.insert(0,str(CAD/"etudes/cablage-atelier-k"))
from controle_connecteurs import enveloppe, enveloppe_torse, enveloppe_tete
from routage_connecteurs import DEST, TORSO
from essai_bague import Etude
from scene_bague import ecrire_stl


def exporter_cordons():
    chemin_robot=CAD/"robot-compact-k.xml"
    e=Etude(CAD/"scene-compact-k.xml")
    xml=ET.parse(chemin_robot)
    assets=xml.find("asset")
    def poser(nom,corps,v,f):
        b=e.d.body(corps)
        stl=DEST.parent/(nom+".stl")
        ecrire_stl(stl,(v-1000*b.xpos)@b.xmat.reshape(3,3),f)
        if assets.find(f"mesh[@name='{nom}']") is None:
            ET.SubElement(assets,"mesh",name=nom,file=stl.relative_to(CAD).as_posix(),scale=".001 .001 .001")
        noeud=xml.find(f".//body[@name='{corps}']")
        geom=noeud.find(f"geom[@name='{nom}']")
        if geom is None:
            geom=ET.SubElement(noeud,"geom",name=nom,type="mesh",mass="0",group="1",contype="0",conaffinity="0")
        geom.set("mesh",nom)
        geom.set("rgba",".16 .20 .24 1" if "USB" in nom else ".47 .25 .13 1")
    lignes=json.loads(DEST.read_bytes())
    for nom,p in lignes.items():
        p=np.array(p)
        if nom in ("USB","JR15","JR17"):
            arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
            def interp(s):
                return np.array([np.interp(s,arc,v) for v in p.T])
            # Montrer exactement les mêmes sections sur les deux côtés de la coupe à 32 mm.
            for s,suffixe in ((0,"debut"),(16,"milieu"),(32,"fin")):
                site=xml.find(f".//site[@name='{nom}_{suffixe}']")
                site.set("pos"," ".join(map(str,(interp(s)-e.t0)@e.r0/1000)))
            p=np.vstack([p[arc<32],interp(32),p[arc>32]])
            coupe=int(np.sum(arc<32))
            v,f=enveloppe(p,2.675,nom)
            taille=len(v)//len(p)
            for etiquette,debut,fin in (("cordon_",0,coupe),("suite_",coupe,len(p)-1)):
                anneaux=v[debut*taille:(fin+1)*taille]
                faces=f[debut*2*taille:fin*2*taille]-debut*taille
                cap=(fin-debut)*taille
                bouts=[[0,j+1,j] for j in range(1,taille-1)]+[[cap,cap+j,cap+j+1] for j in range(1,taille-1)]
                poser(etiquette+nom,TORSO,anneaux,np.vstack([faces,bouts]))
        else:
            poser("suite_"+nom,TORSO,*enveloppe_torse(p,2.675,nom))
    source = CAD/"etudes/cablage-atelier-k/supports-antennes-ouverts"
    kit = ROOT/"impression-mm/biellettes-aliexpress/prototype-chapes-K/coque-prototype"
    terminaisons = DEST.with_name("terminaisons-mobiles.json")
    bouts = json.loads(terminaisons.read_bytes())
    for nom,cote,lettre in (("JR15","gauche","l"),("JR17","droit","r")):
        fichier = "support-antenne-" + cote + ".stl"
        with np.load(source/(nom+".npz")) as trace:
            bouts[nom] = trace["q"].tolist()
        for dossier in (DEST.parent, kit):
            copyfile(source/fichier, dossier/fichier)
        ref = assets.find(f"mesh[@name='antenna_holder_{lettre}_3dprint']")
        ref.set("file",(DEST.parent/fichier).relative_to(CAD).as_posix())
    terminaisons.write_text(json.dumps(bouts,separators=(",",":"))+"\n", encoding="utf-8")
    for nom,p in bouts.items():
        if nom!="JR13":
            poser("terminaison_"+nom,"xl_330",*enveloppe_tete(p,nom))
    xml.write(chemin_robot,encoding="utf-8")


if __name__=="__main__":
    exporter_cordons()
