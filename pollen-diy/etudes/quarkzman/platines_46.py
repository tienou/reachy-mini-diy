"""Variante de montage des porte-fusibles précâblés. Repère d'étude en millimètres."""
import json
from pathlib import Path
import numpy as np
from verifier_implantations import DOSSIER, ICI, gaine, sphere_unitaire, mj, geometrie, monde, solide
from cao import M, boite, cyl, exporter, tube, union
from fixations import bride_pd

POSES = {"F1": (-6.253,12.979,22.694,-37.015,23.452),
         "F2": (-4.897,-12.325,22.155,-34.154,-21.516)}
SORTIE = ICI.parent/"build"/"variante-46-pleine"

def axe(nom):
    x,y,z,t,l = POSES[nom]
    t,l = np.radians([t,l])
    return np.array([x,y,z]), np.array([np.cos(t)*np.cos(l),np.cos(t)*np.sin(l),np.sin(t)])

def enveloppe(nom):
    c,u = axe(nom)
    return tube(c-23*u,c+23*u,5/np.cos(np.pi/64))

def degager_pied_et_plateau(objets):
    # Le couloir part de la cosse réelle. Laisser au moins 1,50 mm de fond
    # au-dessus du plan Z=0 et conserver la façade qui retient la bascule.
    bascule=json.loads((DOSSIER/"passages-46.json").read_text("utf8"))["bascule"]
    bille=sphere_unitaire()
    canal=gaine(bascule["trajet_mm"],bascule["rayon_mm"]+3.26,bille)
    ouverture=canal ^ boite([-39,-31,1.50],[-16,0,17])
    pied=objets["body_foot_3dprint"]
    plateau=objets["body_turning_3dprint"]
    fraisage=enveloppe("F2").minkowski_sum(bille.scale(3.15))
    # Contrôler la rive du lamage Ø4,56 mm et le passage de la vis Ø2,24.
    # Les cylindres de contrôle englobent les deux portions du perçage.
    copeau=plateau ^ fraisage
    if copeau.min_gap(cyl(0,-6,2.29,29.79,31.9),8)<1.05:
        raise ValueError("Échancrure trop proche du lamage du plateau")
    if copeau.min_gap(cyl(0,-6,1.13,31.9,32.51),8)<2.0:
        raise ValueError("Échancrure trop proche du passage de vis")
    for nom,forme in (("body_foot_3dprint",pied-ouverture),
                      ("body_turning_3dprint",plateau-fraisage)):
        if forme.is_empty() or len(forme.decompose())!=1:
            raise ValueError("La correction sépare la pièce "+nom)
        objets[nom]=forme


def maquettes():
    modele = mj.MjModel.from_xml_path(str(ICI/"scene-fixations-options.xml"))
    d=mj.MjData(modele)
    mj.mj_forward(modele,d)
    objets={}
    for i in range(1,modele.ngeom):
        if modele.geom_group[i]==3: continue
        n=modele.geom(i).name or modele.mesh(modele.geom_dataid[i]).name
        if n.startswith(("porte-fusible","platine-amovible-fusible")):continue
        v,faces=geometrie(modele,i)
        v=monde(d,i,v)
        if v[:,2].min()<75: objets[n]=solide(v,faces)
    objets["bride-cartouche-pd"]=bride_pd()
    degager_pied_et_plateau(objets)
    return modele,d,objets

def berceau(nom, objets):
    c,u=axe(nom)
    signe=np.sign(c[1])
    pied=objets["body_foot_3dprint"]
    # Deux selles ouvertes vers le haut et un canal transversal pour le collier.
    pieces=[]
    for h in (6.,14.):
        ref=c+h*u
        selle=tube(ref-2.6*u,ref+2.6*u,6.45)
        selle ^= boite(ref+[-12,-11,-12],ref+[12,11,-.3])
        selle -= tube(c-25*u,c+25*u,5.25)
        haut=ref+[0,0,-5.7]
        plot=boite(haut+[-2,-2,-1.7],haut+[2,2,.8])
        x=-10 if h==6 else 10
        cy=27*signe
        pied_plot=np.array([x,cy,3.8])
        nervure=M.batch_hull([plot,boite(pied_plot+[-1.85,-1.85,-1.6],pied_plot+[1.85,1.85,.3])])
        nervure -= tube(c-25*u,c+25*u,5.25)
        pieces.extend([selle, nervure, cyl(x,cy,2.8,1.8,6.8)])
    premier,dernier=[c+h*u+[0,0,-6.5] for h in (6.,14.)]
    pieces.append(tube(premier,dernier,1.45))
    plate=union(pieces)-pied
    plate-=tube(c-25*u,c+25*u,5.25)
    for x in (-10,10):plate-=cyl(x,27*signe,.82,1.,6.15)
    return plate

def ecrire():
    SORTIE.mkdir(parents=True,exist_ok=True)
    modele,d,objets=maquettes()
    report={}
    for nom in POSES:
        forme=enveloppe(nom)
        support=berceau(nom,objets)
        exporter(SORTIE/(nom+"-platine.stl"),support)
        report[nom]={"corps_jeu_mm":{p:round(forme.min_gap(objets[p],20),4) for p in ("body_foot_3dprint","bearing_6012zz","body_turning_3dprint")},
                     "platine_jeu_roulement_mm":round(support.min_gap(objets["bearing_6012zz"],20),4),
                     "platine_solides":len([o for o in support.decompose() if o.volume()>.01]),
                     "interferences_platine_mm3":{p:round((support^o).volume(),3) for p,o in objets.items() if (support^o).volume()>.001}}
    exporter(SORTIE/"bride-cartouche-pd.stl",bride_pd())
    (SORTIE/"platines.json").write_text(json.dumps(report,indent=2),"utf8")
    print(report)

if __name__=="__main__":
    ecrire()
