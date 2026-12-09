"""Adaptation des ancrages au prototype Pollen. Coordonnées d'étude en millimètres."""
import json
import xml.etree.ElementTree as ET

import numpy as np
from scipy.spatial import cKDTree
from manifold3d import CrossSection
from cao import M, boite, cyl, exporter, tube, union
from construire import ICI
from platine import repere
from moyeux_mg90s import appliquer as monter_moyeux
from distribution import distribution
from clips_mg90s import guides_montes
from retenues_cablage import retenues_montees
from verifier import geometrie, mj, monde, solide

DOSSIER = ICI / "pieces" / "fixations"
SOURCE = "reachy_pollen_emboitement-options.xml"
# Trois secteurs amovibles, entre lesquels les cosses et les deux fils restent accessibles.
ANGLES_HP = (77, 175, 282)


def points(s):
    return s.to_mesh().vert_properties[:, :3]


class Montage:
    def __init__(self):
        self.xml = ET.parse(ICI / SOURCE)
        self.m = mj.MjModel.from_xml_path(str(ICI / SOURCE))
        self.d = mj.MjData(self.m)
        mj.mj_forward(self.m,self.d)
        self.ids = {}
        self.formes = {}
        self.ajouts = {}
        self.vides = {}
        self.rapport = {}
        for g in range(self.m.ngeom):
            if self.m.geom_bodyid[g] and self.m.geom_group[g] != 3:
                nom = self.m.geom(g).name or self.m.mesh(self.m.geom_dataid[g]).name
                self.ids.setdefault(nom, g)

    def forme(self, nom):
        if nom not in self.formes:
            g = self.ids[nom]
            v,f = geometrie(self.m, g)
            self.formes[nom] = solide(monde(self.d, g, v), f)
        return self.formes[nom]

    def ancrer(self, hote, selle, departs, interdits):
        """Relier chaque appui à une surface du support, sans traverser les volumes réservés."""
        socle = self.forme(hote)
        surface = points(socle)
        arbre = cKDTree(surface)
        nervures = []
        for depart in departs:
            depart = np.asarray(depart)
            if (M.sphere(2.,16).translate(depart) ^ socle).volume() > 5:
                continue
            distances, indices = arbre.query(depart, k=min(8000,len(surface)))
            termine = False
            for index in indices[::3]:
                vise = surface[index].astype(float)
                vect = vise-depart
                if np.linalg.norm(vect) < .1: continue
                fin = vise + .9*vect/np.linalg.norm(vect)
                branche = tube(depart,fin,1.9)
                if (branche ^ socle).volume() < 3.: continue
                if any((branche ^ composant).volume() > .015 for composant in interdits): continue
                nervures.append(branche)
                termine = True
                break
            if not termine:
                raise ValueError(f"Aucun ancrage libre sur {hote} depuis {depart.round(2)}")
        self.ajouts.setdefault(hote, []).extend([selle, *nervures])

    def sauver(self, nom, piece, g, remplace=False):
        fichier = DOSSIER / (nom+".stl")
        # Exporter dans le repère du corps propriétaire pour que le support suive
        # rigoureusement le même solide pendant le lacet et les mouvements de tête.
        parent = self.m.geom_bodyid[g]
        r = self.d.xmat[parent].reshape(3,3).T
        objet = piece.transform(np.c_[r,-1000*r@self.d.xpos[parent]])
        exporter(fichier,objet)
        xml_parent=self.xml.find(f".//worldbody//body[@name='{self.m.body(parent).name}']")
        if remplace:
            ident=self.m.mesh(self.m.geom_dataid[g]).name
            el=xml_parent.find(f"geom[@mesh='{ident}']")
            asset=self.xml.find(f"asset/mesh[@name='{ident}']")
        else:
            asset=ET.SubElement(self.xml.find("asset"),"mesh",name=nom)
            el=ET.SubElement(xml_parent,"geom",name=nom,mesh=nom,type="mesh",group="1",mass="0",contype="0",conaffinity="0",rgba=".38 .45 .48 1")
        asset.set("file",fichier.relative_to(ICI).as_posix())
        asset.set("scale",".001 .001 .001")
        el.set("pos","0 0 0")
        el.set("quat","1 0 0 0")
        self.rapport[nom] = {"volume_mm3":round(piece.volume(),2), "solides":len([p for p in piece.decompose() if p.volume()>.01])}

    def finir(self):
        for hote in sorted(self.ajouts.keys() | self.vides.keys()):
            piece=union([self.forme(hote),*self.ajouts.get(hote,[])])-union(self.vides.get(hote,[]))
            self.sauver(hote+"-equipe",piece,self.ids[hote],True)
        monter_moyeux(self.xml)
        path=ICI/"reachy_pollen_fixations-options.xml"
        self.xml.write(path,encoding="utf-8",xml_declaration=True)
        scene=ET.parse(ICI/"scene-emboitement-options.xml")
        scene.find("include").set("file",path.name)
        scene.write(ICI/"scene-fixations-options.xml",encoding="utf-8",xml_declaration=True)


def carte_pi(m):
    # Le circuit a quatre vrais trous. L'ancienne boîte de 4 mm servait
    # seulement au contrôle d'encombrement et traversait les nouveaux appuis.
    p,r=repere("pi")
    piece=boite([-42.5,-28,-.8],[42.5,28,.8])
    for x in (-39.,19.):
        for y in (-24.5,24.5):
            piece-=cyl(x,y,1.375,-2,2)
    piece=piece.transform(np.c_[r,p])
    m.sauver("pi4-circuit-gabarit",piece,m.ids["pi4_pcb"])
    parent=m.xml.find(".//body[@name='body_down_3dprint']")
    parent.remove(parent.find("geom[@name='pi4_pcb']"))
    parent.find("geom[@name='pi4-circuit-gabarit']").set("name","pi4_pcb")
    m.formes["pi4_pcb"]=piece


def cartes(m):
    p,r=repere("pi")
    place=lambda s:s.transform(np.c_[r,p])
    # Du côté opposé au connecteur USB-A : premier entraxe à 3,5 mm du bord.
    # Face réelle du PCB à 0,8 mm du plan médian ; le gabarit visuel fait 4 mm.
    # Les appuis se montent côté composants. Les ports restent du côté opposé.
    for x in (-39.,19.):
        for y in (-24.5,24.5):
            plot=place(cyl(x,y,2.65,.8,7.3))
            trou=place(cyl(x,y,1.02,.4,8))
            depart=p+r@np.array([x,y,5.7])
            m.ancrer("platine_henge_servo",plot,[depart],[m.forme(n) for n in ("pi4_pcb","pi4_ports","pi4_gpio","pi4_usbc","pi4_fiches","pi4_composants","henge","servo2040_cablee","contreplaque_henge_servo")])
            m.vides.setdefault("platine_henge_servo",[]).append(trou)

    prise = m.forme("pi4_usbc").minkowski_sum(M.sphere(.7,12))
    m.vides.setdefault("platine_henge_servo", []).append(prise)

    # La membrane regarde le haut. Les trois vis serrent sur la lèvre métallique
    # au travers de pattes séparées. La butée arrière porte sur le moteur du HP.
    p,r=repere("hp")
    place=lambda s:s.transform(np.c_[r,p])
    base=cyl(0,0,9.,-14.6,-12.1)
    departs=[]
    for i,angle in enumerate(np.radians(ANGLES_HP)):
        direction=np.array([np.cos(angle),np.sin(angle),0])
        x,y,_=direction*27.9
        a=np.array([x,y,-13.65])
        base+=tube([0,0,-13.65],a,1.5)
        base+=cyl(x,y,2.55,-14.5,12.1)-cyl(x,y,1.02,4.1,13)
        patte=M.batch_hull([cyl(x,y,2.55,12.1,14.4),
                            cyl(*(24.85*direction)[:2],.70,12.1,14.4)])-cyl(x,y,1.38,11.8,14.8)
        m.sauver(f"patte-hp-{i+1}",place(patte),m.ids["hp_5w_gabarit"])
        departs.append(p+r@a)
    m.ancrer("contreplaque_henge_servo",place(base),departs,[m.forme(n) for n in
             ("hp_5w_gabarit","servo2040_cablee","sortie_fils_jr","fiches_jr","henge","platine_henge_servo")])


def moteurs(m):
    for nom in m.ids:
        if not nom.startswith("mg90s_"): continue
        antenne="antenna" in nom
        pied=nom.endswith("yaw")
        j=nom.split("_")[-1]+"_antenna" if antenne else "yaw_body" if pied else nom.removeprefix("mg90s_")
        axe=m.d.joint(j).xaxis.copy()*(-1 if antenne else 1)
        p=1000*m.d.joint(j).xanchor
        u=np.array([1.,0.,0.]) if pied else np.array([0.,0.,1.])
        u-=axe*np.dot(u,axe);u/=np.linalg.norm(u)
        r=np.column_stack([u,np.cross(axe,u),axe])
        moteur=m.forme(nom)
        loc=moteur.transform(np.c_[r.T,-r.T@p])
        # Les oreilles du maillage comportent deux vrais perçages de Ø2,2.
        niveaux=np.unique(np.round(points(loc)[:,2],3))
        for z0,z1 in zip(niveaux,niveaux[1:]):
            if not 2.45 < z1-z0 < 2.55:continue
            boucles=loc.slice((z0+z1)/2).to_polygons()
            trous=[(b.min(0)+b.max(0))/2 for b in boucles if np.allclose(np.ptp(b,axis=0),2.2,atol=.12)]
            if len(trous)==2: break
        else: raise ValueError("Oreilles absentes "+nom)
        hote=("antenna_holder_"+("l" if "left" in nom else "r")+"_3dprint" if antenne
              else "body_foot_3dprint" if pied else "platine_henge_servo")
        place=lambda s:s.transform(np.c_[r,p])
        degagement=moteur.minkowski_sum(M.sphere(.25,8))
        # Dégager l'enveloppe du boîtier tout en laissant chaque oreille
        # en appui sur la face du plot au serrage.
        for x,y in trous:
            degagement -= place(cyl(x,y,2.35,z0-5.,z0))
        m.vides.setdefault(hote,[]).append(degagement)
        if not antenne and not pied:m.vides.setdefault("contreplaque_henge_servo",[]).append(degagement)
        for x,y in trous:
            appui=place(cyl(x,y,2.35,z0-5.0,z0))
            pilote=place(cyl(x,y,.82,z0-5.3,z0+4))
            depart=p+r@np.array([x,y,z0-3.1])
            if not pied and not antenne:
                hote="contreplaque_henge_servo" if depart[2]>75 else "platine_henge_servo"
            m.ancrer(hote,appui,[depart],[moteur])
            m.vides.setdefault(hote,[]).append(pilote)


def camera(m):
    # Ø2 dans les quatre coins du module 25 × 25, plan YZ ; entrée par l’arrière.
    g=m.ids["ov4689_camera"]
    v,_=geometrie(m.m,g); v=monde(m.d,g,v)
    xmin,ymin,zmin=v.min(0); xmax,ymax,zmax=v.max(0)
    # Face bordée de la carte, relevée à partir des quatre perçages du maillage.
    faces=np.unique(np.round(v[:,0],3))
    face=next(x for x in faces if x>xmin+3 and x<xmin+8)
    for y in (ymin+2,ymax-2):
        for z in (zmin+2,zmax-2):
            a=np.array([face,y,z]);b=a+[5,0,0]
            m.ancrer("lens_cap_d40_3dprint",tube(a,b,2.35),[b-[1.6,0,0]],
                     [m.forme(n) for n in ("ov4689_camera","flex_xiao","nappe_flex","lecteur_pn532","coaxial_nfc","big_lens_d40","glasses_dolder_3dprint","head_front_3dprint")])
            m.vides.setdefault("lens_cap_d40_3dprint",[]).append(tube(a-[.5,0,0],b,.8))


def bride_pd():
    # Le fil du PD sort à (-27, 15, 7). Ramener la traverse vers l'arrière
    # au centre tout en gardant les deux portées et perçages d'origine.
    profil = [(-32.,6.6), (-28.4,6.6), (-28.4,9.0), (-32.4,12.3),
              (-32.4,17.7), (-28.4,20.0), (-28.4,22.4), (-32.,22.4),
              (-32.,21.8), (-35.8,18.3), (-35.8,11.7), (-32.,8.3)]
    traverse = CrossSection([profil]).extrude(2.1).translate([0,0,8.5])
    for y in (6.6,22.4):
        traverse += cyl(-30.2,y,2.4,8.5,10.6)
        traverse -= cyl(-30.2,y,1.14,8,11)
    return traverse


def cablage(m):
    # Cartouche démontable par les deux trous existants du pied (entraxe 18).
    # Espace carte pour la Joy-IT COM-ZYPDS 19 x 10 x 5 mm. La prise regarde -X.
    # Portée arrière du connecteur réglée au montage par des cales minces.
    socle=boite([-48.5,8.15,2.4],[-28.,20.85,4.0])
    for y in (8.15,19.7):
        socle+=boite([-48.5,y,3.8],[-29.,y+1.15,6.1])
    for y in (5.5,23.5):
        a=np.array([-48.5,y,6.3]); b=a+[4.8,0,0]
        socle+=tube(a,b,3.25)
        socle+=boite([-48.5,min(y,14.5),3.7],[-43.7,max(y,14.5),5.0])
        socle-=tube(a-[1,0,0],b+[.2,0,0],1.22)
    # Une traverse amovible porte sur les rives du PCB. Les sorties de puissance
    # passent dans son ouverture centrale ; pas de vis à travers la carte.
    for y in (6.6,22.4):
        socle+=cyl(-30.2,y,2.4,2.4,8.45)
        socle-=cyl(-30.2,y,.83,3.3,9)
    m.sauver("cartouche-usbc-pd",socle,m.ids["body_foot_3dprint"])
    m.sauver("bride-cartouche-pd",bride_pd(),m.ids["body_foot_3dprint"])
    # Pontets pour les colliers de 2,5 mm. Le câble entre de côté, même avec
    # les prises déjà serties. Ne jamais enfiler un USB-A dans le toron du cou.
    def pontet(hote, nom, centre, angle):
        local=boite([-4.4,-2.4,0],[4.4,2.4,4.8])-boite([-2.2,-2.8,-.4],[2.2,2.8,2.15])
        local=local.rotate([0,0,angle]).translate(centre)
        bouts=[np.array(centre)+np.array([3.3*np.cos(np.radians(angle))*k,3.3*np.sin(np.radians(angle))*k,1.]) for k in (-1,1)]
        m.ancrer(hote,local,bouts,[m.forme(n) for n in ("pi4_pcb","pi4_fiches","pi4_usbc","henge","servo2040_cablee","hp_5w_gabarit")])
    pontet("body_down_3dprint","puissance",[-47.,46.,39.],-42)
    pontet("body_down_3dprint","usb",[43.,-35.,44.],55)
    # La paire HP suit X à Y=-33,58, Z=102,01. Le collier entoure le fil
    # par le côté. Laisser 2 mm entre la traverse et l'enveloppe du fil.
    centre = np.array([20.17, -25.38, 102.01])
    def placer(piece):
        return piece.rotate([90, 0, 0]).translate(centre)
    lumiere = placer(boite([-2.2,-3.3,-.4], [2.2,3.3,2.15]))
    guide = placer(boite([-4.4,-2.4,0], [4.4,2.4,4.8])) - lumiere
    pieds = [centre + [x,-1.,0.] for x in (-3.3,3.3)]
    hote = "contreplaque_henge_servo"
    m.ancrer(hote,guide,pieds,[m.forme(n) for n in ("pi4_pcb","henge","servo2040_cablee","hp_5w_gabarit")])
    m.vides.setdefault(hote, []).append(lumiere)


def clips_servos(m):
    traces = json.loads((ICI / "passages-branches.json").read_text(encoding="utf-8"))
    for _, support, clip in guides_montes(traces):
        m.ajouts.setdefault(support, []).append(clip)


def enveloppe_arrondie(trajet, rayon):
    boule = M.sphere(rayon, 36)
    sections = [boule.translate(p) for p in trajet]
    return union(M.batch_hull([a, b]) for a, b in zip(sections, sections[1:]))


def passage_q2(m, traces):
    """Réserver le passage de la paire EXT dans les nervures intérieures de la coque."""
    q2 = next(t for t in traces if t["de"] == "Q2" and t["vers"] == "bornier")
    hote = "body_down_3dprint"
    gorge = enveloppe_arrondie(q2["points_mm"][183:278], 6.28)
    if (gorge ^ union(m.ajouts[hote])).volume() > .01:
        raise ValueError("Le passage EXT empiète sur une fixation ajoutée")
    m.vides.setdefault(hote, []).append(gorge)


def passage_s6(m, traces):
    """Dégager le cordon S6 et relier les deux rives de la gorge par une nervure."""
    hote = "contreplaque_henge_servo"
    s6 = next(t for t in traces if t["de"] == "JR 11" and t["vers"] == "S6")
    # Coordonnées en mm, repère neutre du montage. Les extrémités entrent dans les deux rives.
    trajet_nervure = (
        (12.0, 29.0, 98.0),
        (14.001, 29.03, 98.765),
        (17.0, 29.97, 99.97),
        (21.0, 30.0, 99.999),
        (24.0, 30.031, 99.234),
        (26.0, 31.031, 98.001),
        (26.999, 32.001, 97.296),
        (28.703, 34.0, 97.001),
        (28.999, 36.0, 97.03),
        (29.031, 38.0, 97.766),
        (29.296, 39.0, 98.265),
        (30.736, 41.0, 99.704),
        (31.265, 42.0, 99.969),
        (34.999, 46.0, 99.703),
        (36.703, 48.0, 97.999),
        (37.0, 50.703, 95.0),
        (37.0, 51.0, 88.0),
    )

    gorge = enveloppe_arrondie(s6["points_mm"][:50], 4.95)
    nervure = enveloppe_arrondie(trajet_nervure, 2.45)
    m.vides.setdefault(hote, []).append(gorge)
    plaque = union([m.forme(hote), *m.ajouts[hote]]) - union(m.vides[hote])
    rives = [p for p in plaque.decompose() if p.volume() > 1.]
    # La nouvelle gorge laisse le voile continu. Vérifier les deux pieds de la
    # nervure, y compris si un autre trajet a partagé le voile en deux rives.
    ancrage = plaque ^ (nervure - gorge)
    pieds = [M.sphere(8, 24).translate(trajet_nervure[i]) for i in (0, -1)]
    if not rives or any((rive ^ nervure).volume() < 10 for rive in rives):
        raise ValueError("Rive insuffisamment reliée à la nervure S6")
    if min((ancrage ^ pied).volume() for pied in pieds) < 10:
        raise ValueError("Pied de nervure S6 insuffisamment ancré")
    if len([p for p in (plaque + (nervure - gorge)).decompose() if p.volume() > .01]) != 1:
        raise ValueError("Contre-plaque S6 discontinue")
    m.ajouts[hote].append(nervure)


def degager_supports_servo(m, traces):
    """Réserver les sorties électriques autour des deux supports dans le repère du torse."""
    par_branche = {(t["de"], t["vers"]): t for t in traces}
    # Longueurs indexées sur les tracés de fabrication, rayon du câble inclus à la découpe.
    platine = "platine_henge_servo"
    contreplaque = "contreplaque_henge_servo"
    passages = (
        (platine, "F1 sortie", "Q1", 50, 70, 1.05),
        (platine, "Henge", "F2", 123, 148, 1.15),
        (platine, "GPIO", "reprise cou", 0, 25, 1.10),
        (contreplaque, "GPIO", "reprise cou", 40, 62, 1.10),
        (platine, "GPIO", "LTR303", 0, 24, 1.15),
        (platine, "JR 7", "S4", 89, 130, 1.05),
        (contreplaque, "JR 7", "S4", 23, 42, 1.05),
        (contreplaque, "JR 3", "S2", 0, 13, 1.0),
        (contreplaque, "JR 9", "S5", 12, 33, 1.55),
    )
    for hote, de, vers, debut, fin, jeu in passages:
        t = par_branche[de, vers]
        gorge = enveloppe_arrondie(t["points_mm"][debut:fin], t["rayon_enveloppe_mm"] + jeu)
        m.vides.setdefault(hote, []).append(gorge)


def retenues_electriques(m):
    traces = json.loads((ICI / "passages-branches.json").read_text(encoding="utf-8"))
    passage_q2(m, traces)
    passage_s6(m, traces)
    degager_supports_servo(m, traces)
    # Imprimer au choix la contre-plaque équipée du guide radar ou la même pièce sans lui.
    radar = None
    for de, vers, hote, centre, (guide, fente, collier) in retenues_montees(traces):
        if vers == "radar":
            radar = hote, guide
        else:
            m.ajouts.setdefault(hote, []).append(guide)
    hote, guide = radar
    g = m.ids[hote]
    parent = m.m.geom_bodyid[g]
    r = m.d.xmat[parent].reshape(3,3).T
    piece = union([m.forme(hote), *m.ajouts.get(hote,[])]) - union(m.vides.get(hote,[]))
    exporter(DOSSIER / "contreplaque-sans-retenue-radar.stl",
             piece.transform(np.c_[r,-1000*r@m.d.xpos[parent]]))
    m.ajouts.setdefault(hote, []).append(guide)


def jack_audio(m):
    # Perçage Ø8 existant, indépendant des deux fixations USB-C.
    y, z = -8., 6.6
    def rond(x1, x2, rayon):
        return tube([x1,y,z], [x2,y,z], rayon)
    # Lamage côté intérieur. L'entretoise à épaulement réduit le passage à M6.
    hote = "body_foot_3dprint"
    m.vides.setdefault(hote, []).append(rond(-50.15,-47.9,5.55))
    insert = rond(-50.96,-50.12,3.88) + rond(-50.14,-49.40,5.4)
    m.sauver("insert-jack-35-m6", insert-rond(-52,-48,3.13), m.ids[hote])
    # Même siège, dos élargi. Le cache est livré séparément pour choisir au montage.
    exporter(DOSSIER/"obturateur-jack-35.stl", cyl(0,0,5.4,0,.74)+cyl(0,0,3.88,.70,1.56))
    # Réserve du boîtier SJ1-3513 et des trois fils soudés, broches vers le côté.
    reserve = boite([-49.39,-14.15,1.2],[-29.,-.2,12.0])
    # La poche laisse 1,1 mm de fond sous la réserve des soudures.
    poche = boite([-49.39,-14.35,1.1],[-28.8,0.,12.2])
    m.vides[hote].append(poche)
    m.sauver("jack-audio-volume-reserve", reserve, m.ids[hote])


def voyant(m):
    # Le trou de lumière Ø2,5 reste tel quel. La LED Ø3 s'installe par l'intérieur.
    def rond(x1, x2, rayon):
        return tube([x1,-29.-.40*(x1+51),10.1], [x2,-29.-.40*(x2+51),10.1], rayon)
    hote = "body_foot_3dprint"
    support = rond(-49.3,-45.0,2.50) - rond(-49.5,-44.8,1.56)
    support -= boite([-48.7,-32.0,11.4],[-44.9,-30.8,13.3])
    m.ajouts.setdefault(hote, []).append(support)
    m.vides.setdefault(hote, []).append(rond(-49.75,-44.8,1.56))
    # Colerette de LED et fils pliés vers le centre du socle.
    reserve = rond(-48.99,-44.9,1.5) + rond(-44.9,-43.8,1.9)
    reserve += boite([-44.0,-32.9,9.4],[-32.,-30.8,10.9])
    m.sauver("voyant-3mm-reserve",reserve,m.ids[hote])
    bouchon = cyl(0,0,1.85,0,1.1) + cyl(0,0,1.51,1.05,5.1)
    exporter(DOSSIER/"obturateur-voyant.stl",bouchon)


def produire():
    m=Montage()
    for etape in (carte_pi,cartes,moteurs,camera,cablage,jack_audio,voyant,distribution,clips_servos,retenues_electriques):
        etape(m)
        print(etape.__name__,flush=True)
    m.finir()
    echantillon = (union([m.forme("body_foot_3dprint"), *m.ajouts["body_foot_3dprint"]])
                   - union(m.vides["body_foot_3dprint"])) ^ boite([-52,-35,0],[-45,29,15.4])
    exporter(DOSSIER/"essai-facade-arriere.stl", echantillon.rotate([0,90,0]))
    return m.rapport


if __name__=="__main__":
    print(json.dumps(produire(),ensure_ascii=False,indent=2))
