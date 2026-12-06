"""Ancrages des deux coupures, du porte-fusible à lame et de la bascule."""
import numpy as np
from cao import M, boite, cyl, tube, union


def distribution(m):
    # Deux passages indépendants à travers la platine. Ils relient la cavité
    # au centre du roulement aux flancs sans entamer ses bagues ni le PCB.
    platine = "platine_henge_servo"
    for a,b,r in (((-10,23,42),(-16,49,42),6.3),
                  ((-10,-24,42),(-19,-48,46.6),5.4)):
        # Lumières oblongues. Deux voies côte à côte évitent que les départs
        # de F2 et les fils du lacet se retrouvent empilés devant le roulement.
        offset = np.array([3.2 if a[1]>0 else 2.2,0.,0.])
        decoupe = M.batch_hull([tube(a-offset,b-offset,r),tube(a+offset,b+offset,r)])
        m.vides.setdefault(platine, []).append(decoupe)
    # Dégagement peu profond sur la face de la contre-plaque côté fiches JR.
    # Protéger les ancrages ajoutés pour le HP et les oreilles de servos.
    haut = "contreplaque_henge_servo"
    bord = tube([1.,5.,77.0],[5.5,29.,78.8],5.3)
    renforts = union(m.ajouts[haut]).minkowski_sum(M.sphere(.8,8))
    m.vides.setdefault(haut, []).append(bord-renforts)
    # Passage JR 13 entre le contrôleur et le lacet, en mm dans le repère du pied.
    ligne_jr = [(5.63,12.86,83.44),(7.59,19.78,81.84),(9.78,24.63,82.92),
                (11.21,26.51,84.59),(15.95,29.56,91.69),(19.,32.67,93.57),
                (20.99,36.23,94.05),(20.83,41.67,94.18),(17.17,48.11,93.10),
                (15.01,50.01,91.51),(8.95,52.31,87.30),(5.48,54.29,80.81),
                (4.88,54.75,56.46),(6.97,55.41,44.71),(7.50,54.27,40.98),
                (6.48,51.18,39.15),(6.12,47.17,39.72),(7.87,41.60,41.30),
                (8.76,32.90,41.18),(9.27,19.09,39.21),(10.09,11.37,36.50),
                (12.20,8.01,32.03),(20.06,6.03,27.39),(22.24,7.58,24.71),
                (22.97,10.10,21.03),(22.88,10.37,16.45)]
    bille = M.sphere(5.65,32)
    sections = [bille.translate(p) for p in ligne_jr]
    canal_jr = union(M.batch_hull([a,b]) for a,b in zip(sections,sections[1:]))
    for hote in (platine,haut,"body_turning_3dprint"):
        ancrages = m.ajouts.get(hote,[])
        canal = canal_jr - union(ancrages).minkowski_sum(M.sphere(.8,8)) if ancrages else canal_jr
        m.vides.setdefault(hote,[]).append(canal)
    # Arrondir localement le coude près de la nervure, en préservant la
    # nervure entière et une peau de 0,30 mm autour de son volume d'origine.
    coude = [(11.96,24.18,79.69),(12.83,25.65,83.47),
             (13.13,26.14,84.72),(14.87,28.75,88.69)]
    rives = [M.sphere(4.95,32).translate(p) for p in coude]
    lumiere = union(M.batch_hull([a,b]) for a,b in zip(rives,rives[1:]))
    m.vides[haut].append(lumiere - union(m.ajouts[haut]).minkowski_sum(M.sphere(.30,16)))
    pied = "body_foot_3dprint"
    corps = "body_down_3dprint"
    # La découpe de la bascule remplace le trou rond du bouton Pollen.
    # Petit décalage vertical pour garder de la matière au-dessous du clip.
    m.vides.setdefault(pied, []).append(boite([-56,-27.9,.95],[-48.95,-14.5,9.65]))
    m.vides[pied].append(boite([-49,-28.,.85],[-32,-14.4,9.75]))
    m.sauver("bascule-volume-reserve",boite([-48.9,-27.8,1.05],[-32.15,-14.6,9.55]),m.ids[pied])
    interdits = [m.forme(n) for n in ("pi4_pcb","henge","servo2040_cablee","pi4_fiches","pi4_usbc","bearing_6012zz","mg90s_yaw")]

    def berceau(hote,nom,centre,dimensions):
        x,y,z = centre
        lx,ly,h = dimensions
        a,b = lx/2,ly/2
        # Deux traverses ouvertes, attachées indépendamment. Le collier passe
        # sous chaque pont et entoure les bords isolés de la pièce démontable.
        for dx in (-.31*lx,.31*lx):
            support=boite([x+dx-2.8,y-b-1.6,z-2.6],[x+dx+2.8,y+b+1.6,z])
            fente=boite([x+dx-1.6,y-b-2,z-2.65],[x+dx+1.6,y+b+2,z-1.15])
            support-=fente
            if hote==pied:
                m.vides.setdefault(hote, []).append(fente)
            for signe in (-1,1):
                bord=y+signe*(b+.9)
                support+=boite([x+dx-2.8,bord-.7,z-.5],[x+dx+2.8,bord+.7,z+1.4])
            depart=np.array([x+dx,y+b+.7,z-1.5])
            m.ancrer(hote,support,[depart],interdits)
        reserve=boite([x-a,y-b,z],[x+a,y+b,z+h])
        m.vides.setdefault(hote, []).append(reserve)
        m.sauver(nom,reserve,m.ids[hote])

    berceau(corps,"coupure-generale-2814",(-40,-45,40.5),(22.86,20.32,4.1))
    berceau(corps,"coupure-servos-2815",(57,14,35.5),(22.86,20.32,4.1))
    for repere, y, nom in (("F1",17,"porte-fusible-lame-reserve"),
                           ("F2",-17,"porte-fusible-servos-reserve")):
        # Face inférieure plane à Z=1,8. Les colliers sont passés avant montage.
        plateau = boite([-17,y-8.6,1.8],[17,y+8.6,3.55])
        for x in (-14.,14.):
            canal = boite([x-1.6,y-9.2,1.28],[x+1.6,y+9.2,2.77])
            plateau -= canal
            m.vides[pied].append(canal)
            for s in (-1,1):
                bord = y+s*7.9
                plateau += boite([x-2.8,bord-.6,3.48],[x+2.8,bord+.6,4.85])
        # Deux vis fraisées introduites sous le pied, entraxe nominal 20 mm.
        for s in (-1,1):
            x, cy = s*10, y+np.sign(y)*10
            plateau += cyl(x,cy,2.8,1.8,6.8)
            plateau -= cyl(x,cy,.82,1.65,6.15)
            m.vides[pied].extend([cyl(x,cy,1.1,-.2,2.1),
                                 M.cylinder(1.15,2.25,1.10,64).translate([x,cy,-.05])])
        reserve = boite([-18,y-7,3.55],[18,y+7,25.55])
        m.vides[pied].append(reserve)
        # Échancrer la platine autour des nervures du pied et des plots du lacet.
        zone = boite([-22,y-14,1.81],[22,y+14,9])
        relief = union([m.forme(pied), *m.ajouts[pied]]) ^ zone
        if not relief.is_empty():
            plateau -= relief.minkowski_sum(M.sphere(.23,12))
        m.sauver("platine-amovible-fusible-"+repere,plateau,m.ids[pied])
        m.sauver(nom,reserve,m.ids[pied])
