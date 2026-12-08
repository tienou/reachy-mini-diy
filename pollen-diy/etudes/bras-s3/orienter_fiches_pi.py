"""Comparer les sorties de cordons réellement orientables sur la coque Pollen."""
import json
import re
import sys

import numpy as np
from scipy.spatial.transform import Rotation

import petite_rehausse as recherche
import compartiment_bas as bas

OUT = recherche.OUT / "fiches-orientees"


def arc(depart, axe, cote, rayon, fil):
    """Portion droite, coude à 90 degrés, puis portion libre de 5 mm."""
    p = np.array(depart, dtype=float)
    a, b = np.array(axe), np.array(cote)
    debut = p + 3*a
    points = [p, debut]
    for angle in np.linspace(0, np.pi/2, 13)[1:]:
        points.append(debut + rayon*(np.sin(angle)*a + (1-np.cos(angle))*b))
    points.append(points[-1]+5*b)
    return bas.enveloppe(points, fil)


def pi_equipe(c, sens, vertical):
    elements = bas.normaliser(c, bas.PI, "pi4_ports", np.zeros(3))
    coude_lateral = abs(sens)==2
    sens = int(np.sign(sens))
    # Les blocs des fiches restent enfichés dans leurs prises d'origine.
    # Pour les USB-A, seule la partie souple du cordon change de direction.
    for index, y in enumerate((0,10,20)):
        cote = (0,0,vertical) if vertical else (0,sens,0)
        elements[f"cordon_USB_{index}"] = arc((25.5,y,0),(1,0,0),cote,10,2)
    if coude_lateral:
        # Variante de fiche latérale suivant le gabarit Goobay déjà coté
        # pour la Servo 2040. L'axe d'insertion reste au bord du Pi.
        axe=np.array([-65.,-28.-11.15+5.1,-4.])
        direction=np.array([sens,0,0])
        elements["pi4_usbc"]=bas.union([
            bas.tube(axe-7.1*direction,axe+17*direction,5.1),
            bas.tube(axe+17*direction,axe+24*direction,4.1),
            bas.boite([-70.7,-32,-7.2],[-59.3,-28,-.8])])
        elements["alimentation"]=arc(axe+24*direction,direction,(0,1,0),10,5.35/2)
    else:
        elements["alimentation"] = arc((-65,-38,-4),(0,-1,0),(sens,0,0),10,2.4)
    elements["debut_GPIO"] = arc((-43,27,0),(0,1,0),(sens,0,0),8,2)
    return bas.union(elements.values())


def henge_equipe(c, sens):
    elements = bas.normaliser(c, bas.HENGE, "henge", np.zeros(3))
    for nom,x,y,r in (("arrivee",35,0,2.5),("F2",-35,-5,2.8),("Pi",-35,5,2.4)):
        elements[nom] = arc((x,y,0),(int(np.sign(x)),0,0),(0,0,sens),10,r)
    return bas.union(elements.values())


def enregistrer(path, donnees):
    path.write_text(json.dumps(donnees, indent=2, ensure_ascii=False), encoding="utf-8")


def etudier(hauteur, famille):
    c = bas.charger(bas.SOURCE)
    haut,pied,obstacles,coques = recherche.modele(c)
    champ = recherche.terrain(haut,pied,coques,hauteur)
    OUT.mkdir(exist_ok=True)
    if famille=="pi":
        variantes = ((f"pi-{sens}-{v}", pi_equipe(c,sens,v)) for sens in (-1,1) for v in (-1,0,1))
    elif famille=="coude":
        variantes = ((f"pi-{sens}-0", pi_equipe(c,sens,0)) for sens in (-2,2))
    else:
        variantes = ((f"henge-{sens}", henge_equipe(c,sens)) for sens in (-1,1))
    for nom, obj in variantes:
        poses = recherche.chercher(champ,obj)
        tries = recherche.classer(obj,poses,hauteur,obstacles)
        enregistrer(OUT/f"{hauteur}_{nom}.json", [s for s,_ in tries])


def bilan(h):
    c=bas.charger(bas.SOURCE)
    familles={}
    for famille in ("pi","henge"):
        candidats=[]
        for path in sorted(OUT.glob(f"{h}_{famille}-*.json")):
            nom=path.stem.split("_")[1]
            params=list(map(int,re.fullmatch(r"(?:pi|henge)-(-?[12])(?:-(-?[01]))?",nom).groups(default="0")))
            obj=pi_equipe(c,*params) if famille=="pi" else henge_equipe(c,params[0])
            for pose in json.loads(path.read_bytes()):
                tr=np.c_[Rotation.from_quat(pose["q"]).as_matrix(),pose["t"]]
                candidats.append((nom,pose,obj.transform(tr)))
        familles[famille]=sorted(candidats,key=lambda row:row[1]["score"])
    essais=[]
    for pi in familles["pi"]:
        for henge in familles["henge"]:
            jeu=pi[2].min_gap(henge[2],4)
            score=pi[1]["score"]+henge[1]["score"]+2*max(0,3-jeu)
            essais.append((score,jeu,pi,henge))
    _,jeu,pi,henge=min(essais,key=lambda row:row[0])
    cycle=bas.charger(recherche.OUT/f"cycle-{h}")
    resultat={"hauteur_ajoutee_mm":h,"jeu_entre_appareils_plafonne_a_4_mm":jeu}
    for famille,(nom,pose,obj) in (("pi",pi),("henge",henge)):
        geoms=[g for g in cycle.geoms if cycle.names[g] not in recherche.EXCLUS]
        # Le plateau et les porte-fusibles de remplacement sont pris en compte
        # dans le présélecteur. Leur ancienne géométrie est exclue de ce second contrôle.
        geoms=[g for g in geoms if not any(k in cycle.names[g] for k in ("body_turning_3dprint","porte-fusible","bride-cartouche"))]
        resultat[famille]=dict(variante=nom,pose=pose,cycle=cycle.measure(obj,geoms,3.05),
                               variantes=len(familles[famille]),
                               poses_avec_3_mm=sum(not p["ecarts"] for _,p,_ in familles[famille]))
    enregistrer(OUT/f"resultat-{h}.json",resultat)


def tester_carte_seule(h):
    """Localiser un obstacle qui resterait même avec des fiches plus compactes."""
    c=bas.charger(bas.SOURCE)
    haut,pied,obstacles,coques=recherche.modele(c)
    champ=recherche.terrain(haut,pied,coques,h)
    elements=bas.normaliser(c,bas.PI,"pi4_ports",np.zeros(3))
    carte=bas.union([elements[n] for n in ("pi4_ports","pi4_pcb","pi4_composants","pi4_gpio")])
    poses=recherche.chercher(champ,carte)
    tries=recherche.classer(carte,poses,h,obstacles)
    enregistrer(OUT/f"{h}_carte_sans_fiches.json",[p for p,_ in tries])


def tester_retournement_servo(h):
    etude=bas.etude
    choix=etude.lire("classement-baie.json")[0]
    original=bas.charger(etude.ref.OUT)
    cycle=bas.charger(recherche.OUT/f"cycle-{h}")
    essais={}
    for sens in (choix["sens"],-choix["sens"]):
        pieces=etude.installation(original,dict(choix,sens=sens))
        objets=[pieces[n].translate([0,0,h]) for n in ("fiche_usb_servo","depart_usb")]
        exclus=recherche.EXCLUS|{"fiche_usb_servo","depart_usb","servo2040_cablee"}
        obstacles=[g for g in cycle.geoms if cycle.names[g] not in exclus]
        essais[sens]=cycle.measure(bas.union(objets),obstacles,3.05)
    enregistrer(OUT/f"{h}_retournement_servo.json",dict(sens_initial=choix["sens"],essais=essais))


if __name__=="__main__":
    hauteur=int(sys.argv[1])
    if sys.argv[2]=="bilan":
        bilan(hauteur)
    elif sys.argv[2]=="carte":
        tester_carte_seule(hauteur)
    elif sys.argv[2]=="servo":
        tester_retournement_servo(hauteur)
    else:
        etudier(hauteur,sys.argv[2])
