"""Logements des articulations et perçages radiaux M3 dans le repère tête (mm)."""
from argparse import ArgumentParser
import xml.etree.ElementTree as ET

import numpy as np
from scipy.spatial import HalfspaceIntersection, ConvexHull

from base_etude import M, ROOT, sauver
from cao import tube, union, exporter
from champ import CACHE
from poche_dht import lire_stl
from verifier import mj


def axes_vis(directions, centres):
    """Minimiser le débattement avec trois perçages en miroir dans le plan de la tête."""
    resultat = np.zeros((6,3))
    for i in range(3):
        j = 5-i
        nuage = np.vstack((directions[:,i],directions[:,j]*[1,-1,1]))
        extremites = nuage[ConvexHull(nuage).vertices]
        radial = (centres[i]+centres[i ^ 1])/2
        radial[2] = 0
        radial /= np.linalg.norm(radial)
        tangente = np.array([-radial[1],radial[0],0])
        options = []
        # À 23 mm en arrière du pivot, garder aussi le passage de la clé entre
        # les deux trous distants de 17,3 mm (deux perçages en miroir).
        for lacet in range(-9,10):
            l = np.radians(lacet)
            for pente in range(-16,17):
                p = np.radians(pente)
                n = (radial*np.cos(l)+tangente*np.sin(l))*np.cos(p)+[0,0,np.sin(p)]
                options.append((n,lacet,pente))
        normales = np.array([el[0] for el in options])
        # Plusieurs azimuts peuvent être équivalents à moins de 0,1°.
        index = np.argmin(np.max(np.abs(extremites @ normales.T),axis=0))
        resultat[i] = normales[index]
        resultat[j] = resultat[i]*[1,-1,1]
        print("Paire",i+1,j+1,"lacet/pente",options[index][1:],flush=True)
    return resultat


def preparer(tag, incliner=False):
    base = ROOT/"build/analyse-chapes-K"
    dossier = base/tag
    scene=ET.parse(CACHE/("jupe-"+tag+".xml"))
    inc=scene.find("include")
    robot=ET.parse(CACHE/inc.get("file"))
    m=mj.MjModel.from_xml_path(str(CACHE/("jupe-"+tag+".xml")))
    d=mj.MjData(m)
    centres=None
    orientations=[]
    for phase in np.load(dossier/"poses.npz").values():
        for q in phase:
            d.qpos[:]=q
            mj.mj_kinematics(m,d)
            tete=d.site("head")
            haut=np.array([d.site(f"closing_{i}_2").xpos for i in range(1,6)]+[d.joint("passive_7").xanchor])
            bas=np.array([d.joint(f"passive_{i}").xanchor for i in range(1,7)])
            if centres is None:
                centres=(haut-tete.xpos)@tete.xmat.reshape(3,3)*1000
            axes=(haut-bas)@tete.xmat.reshape(3,3)
            orientations.append(axes/np.linalg.norm(axes,axis=1)[:,None])
    directions=np.asarray(orientations)
    axes_inclines=axes_vis(directions,centres) if incliner else None
    normales=np.array(M.sphere(1,24).to_mesh().vert_properties[:,:3],dtype=float)
    normales/=np.linalg.norm(normales,axis=1)[:,None]
    outils=[]
    bossages=[]
    percages=[]
    for i,c in enumerate(centres):
        proj=directions[:,i]@normales.T
        for debut,fin,rayon in ((-10,5,5),(-35,-10,1.5)):
            largeur=rayon*np.sqrt(np.maximum(0,1-proj**2))
            borne=(np.maximum(debut*proj,fin*proj)+largeur).max(axis=0)+3.42
            # Intersection de demi-espaces contenant chaque position du cylindre.
            interieur=(debut+fin)*.5*directions[0,i]
            pts=HalfspaceIntersection(np.c_[normales,-borne],interieur).intersections
            outils.append(M.hull_points(pts+c))
        normale=(centres[i]+centres[i^1])/2
        normale[2]=0
        normale/=np.linalg.norm(normale)
        if incliner: normale=axes_inclines[i]
        # Reconstituer la matière autour des anciens trous avant reperçage.
        bossages.append(tube(c-16*normale,c-4.9*normale,4.0))
        percages.append(tube(c-23*normale,c+1*normale,1.6))
        # Portée plane pour le tube d'entretoise et accès à l'écrou côté intérieur.
        percages.append(tube(c-12.8*normale,c+1*normale,3.05))
        transversal=np.array([-normale[1],normale[0],0])
        transversal/=np.linalg.norm(transversal)
        # 5,7 mm sur plats pour retenir un écrou M3 pendant le serrage.
        empreinte=M.cylinder(7.,5.7/np.sqrt(3),5.7/np.sqrt(3),6)
        percages.append(empreinte.transform(np.column_stack((transversal,np.cross(normale,transversal),
                                                            normale,c-23*normale))))
    outil=union(outils)
    bossage=union(bossages)
    trous=union(percages)
    pieces={}
    for nom in ("neck_reference_3dprint","selle_bride","head_front_3dprint","head_back_3dprint"):
        asset=robot.find(f"./asset/mesh[@name='{nom}']")
        originale=lire_stl(CACHE/asset.get("file"))
        brut=originale+bossage if nom=="neck_reference_3dprint" else originale
        fini=brut-outil
        if nom=="neck_reference_3dprint":fini-=trous
        pieces[nom]=fini
        resultat=dossier/(nom+("-Ki.stl" if incliner else "-K.stl"))
        exporter(resultat,fini)
        asset.set("file",str(resultat))
        print(nom,"composantes avant/après",len(originale.decompose()),len(fini.decompose()),
              "retrait mm3",round((originale-fini).volume(),3),flush=True)
    cou=pieces["neck_reference_3dprint"]+pieces["selle_bride"]
    assert len(cou.decompose())==1
    suffixe="-incline" if incliner else ""
    exporter(dossier/("cou-avec-selle-K"+suffixe+".stl"),cou)
    portees=[]
    for i,c in enumerate(centres):
        n=(c+centres[i^1])/2;n[2]=0;n/=np.linalg.norm(n)
        if incliner:n=axes_inclines[i]
        t=np.array([-n[1],n[0],0]);t/=np.linalg.norm(t)
        up=np.cross(n,t)
        sections=[]
        for a in np.linspace(0,2*np.pi,36,endpoint=False):
            p=c+2.35*(t*np.cos(a)+up*np.sin(a))
            impacts=cou.ray_cast(p-2*n,p-22*n)
            sections.append([round(float((p-h.position)@n),3) for h in impacts])
        portees.append(sections)
    sauver(dossier/("section-portees-M3"+suffixe+".json"),portees)
    if incliner:
        sauver(dossier/"axes-M3-inclines.json",axes_inclines.tolist())
    nom="cou"+suffixe+"-"+tag
    robot.write(CACHE/(nom+"-robot.xml"),encoding="utf-8")
    inc.set("file",nom+"-robot.xml")
    scene.write(CACHE/(nom+".xml"),encoding="utf-8")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("tag")
    cli.add_argument("--incliner", action="store_true")
    args=cli.parse_args()
    preparer(args.tag,args.incliner)
