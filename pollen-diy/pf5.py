"""Porte-fusibles PF5 horizontaux, dans le repère du pied, en millimètres."""
from cao import M, boite, cyl, tube, union

# Plan GoTronic 09404 / PTF/50. PCB de 22 ou 18,7 x 9,6 x 1,6 mm.
# Les deux conducteurs de puissance rejoignent chacun une broche sous le PCB.
NOMS = {"F1": "porte-fusible-lame-reserve", "F2": "porte-fusible-servos-reserve"}

def enveloppe(signe):
    y = signe*15.
    haut_carte = 9.4
    axe = haut_carte+5.2
    gauche = -20 if signe>0 else -16.7
    carte = boite([gauche,y-4.8,7.8],[2,y+4.8,haut_carte])
    fut = tube([-15.75,y,axe],[12.35,y,axe],6.5)
    fut += boite([-15.75,y-6.5,haut_carte],[12.35,y+6.5,axe])
    fut -= boite([-30,-40,-10],[30,40,haut_carte])
    bouchon = tube([12.35,y,axe],[17.35,y,axe],5)
    piece = carte + fut + bouchon
    if signe<0:
        # Retourner le PF5 moteur, soudures vers le haut et bouchon toujours vers +X.
        piece = piece.mirror([0,0,1]).translate([0,0,26.4])
    for x,nom in ((-14.15,"F1" if signe>0 else "F2"),(-4.15,"F1 sortie" if signe>0 else "F2 sortie")):
        z = 7.0 if signe>0 else 19.4
        contact = [x,y,z]
        piece += cyl(x,y,1.15,min(z,9.4 if signe>0 else 17),max(z,9.4 if signe>0 else 17))
        piece += tube(contact,RACCORDS[nom][0],1.6)
    return piece

# Du contact au point de reprise du faisceau existant. Coordonnées en mm.
RACCORDS = {
    'F1': [
        (-20.0, 17.4, 8.35), (-20.942, 17.095, 7.595), (-22.117, 16.616, 7.375),
        (-23.323, 16.175, 7.257), (-24.542, 15.763, 7.164), (-25.768, 15.373, 7.082),
        (-27.0, 15.0, 7.0),
    ],
    'F1 sortie': [
        (-19.0, 11.3, 8.5), (-18.881, 9.414, 8.641), (-18.707, 7.559, 8.971),
        (-18.438, 5.929, 9.818), (-18.365, 5.916, 11.605), (-18.843, 6.608, 13.298),
        (-19.561, 7.109, 14.973), (-20.312, 7.105, 16.705), (-21.042, 6.712, 18.407),
        (-21.768, 6.115, 20.051), (-22.486, 5.399, 21.651), (-23.16, 4.592, 23.227),
    ],
    'F2': [
        (-16.0, -16.8, 19.4), (-16.008, -17.261, 20.301), (-16.653, -16.903, 20.942),
        (-17.383, -16.204, 21.166), (-18.079, -15.434, 21.248), (-18.75, -14.635, 21.273),
        (-19.384, -13.806, 21.258), (-19.991, -12.957, 21.24), (-20.573, -12.092, 21.223),
        (-21.095, -11.188, 21.235), (-21.547, -10.251, 21.295), (-21.906, -9.282, 21.416),
        (-22.134, -8.285, 21.611), (-22.199, -7.283, 21.886), (-22.04, -6.314, 22.233),
        (-21.665, -5.401, 22.558), (-21.027, -4.809, 22.142), (-20.364, -4.24, 21.587),
        (-19.687, -3.538, 21.216), (-18.976, -2.842, 20.902), (-18.2, -2.211, 20.605),
    ],
    'F2 sortie': [
        (-5.0, -12.0, 19.4), (-5.985, -12.507, 20.461), (-7.038, -13.039, 21.44),
        (-8.172, -13.518, 22.354), (-9.41, -13.785, 23.214), (-10.702, -13.665, 24.013),
        (-11.973, -13.168, 24.709), (-13.221, -12.503, 25.303), (-14.495, -11.846, 25.848),
        (-15.837, -11.315, 26.366), (-17.219, -10.885, 26.874), (-18.62, -10.521, 27.382),
        (-20.019, -10.169, 27.905), (-21.321, -9.678, 28.533), (-22.103, -8.861, 29.541),
        (-22.553, -8.001, 30.729), (-22.934, -7.142, 31.941), (-23.209, -6.206, 33.122),
        (-23.294, -5.138, 34.211), (-23.058, -3.906, 35.069), (-22.383, -2.601, 35.456),
    ],
}

def renseigner_raccords(trace):
    # Le remplacement à nombre de sommets constant préserve les indices des guides.
    for champ, indice in (("de",0),("vers",1)):
        nom = trace[champ]
        if nom not in RACCORDS:
            continue
        if nom == "F2 sortie":
            # Adoucir le passage au-dessus du bord extérieur du roulement.
            for point in trace["points_mm"]:
                x,y,z = point
                if -30 < x < -28 and 37 < y < 44 and 35 < z < 40:
                    point[2] = max(z,round(36.90 - .14*(y-41)**2,4))
        r = RACCORDS[nom]
        trace["sorties_prises_mm"][indice] = list(r[0])
        if champ=="de":
            trace["points_mm"][:len(r)-1] = r[1:]
        else:
            points = r[-2:0:-1] if nom=="F1" else r[:0:-1]
            trace["points_mm"][-len(points):] = points

def platine_pf5(m, repere, signe):
    pied = "body_foot_3dprint"
    y = 15*signe
    volume = enveloppe(signe)
    # Conserver les portées des oreilles du MG90S et le siège du roulement.
    renforts = union(m.ajouts[pied])
    libre = volume.minkowski_sum(M.sphere(3.35,32))
    for nom,r in ((repere,2.5 if signe>0 else 2.8),(repere+" sortie",2.5 if signe>0 else 2.8)):
        pts=RACCORDS[nom]
        spheres=[M.sphere(r+3.35,32).translate(v) for v in pts]
        libre += union(M.batch_hull([a,b]) for a,b in zip(spheres,spheres[1:]))
    libre ^= boite([-40,-32,1.4],[34,32,12.65])+cyl(0,0,29.8,12.6,30)
    m.vides[pied].append(libre-renforts)
    # Deux rails portent le PCB par ses bords ; la gouttière centrale isole les soudures.
    plat = boite([-16,y-7,1.8],[12,y+7,3.8])
    if signe>0:
        for s in (-1,1):
            cy=y+s*4.25
            plat += boite([-15,cy-.55,3.6],[1.8,cy+.55,7.8])
        plat += boite([2.15,y-4.8,3.65],[3.6,y+4.8,9.3])
        plat += boite([5.5,y-5.0,3.6],[10.5,y+5.0,9.4])
    else:
        for x in (-9,8):
            plat += boite([x-2.6,y-5.6,3.6],[x+2.6,y+5.6,9.4])
    # Les fils sous F1 et les flancs du PF5 inversé ont leur propre empreinte.
    plat -= volume
    for x in (-10,10):
        cy=signe*27
        # Branches monoblocs jusqu'aux deux vis existantes du pied.
        plat += boite([x-2.2,min(y,cy),1.8],[x+2.2,max(y,cy),3.7])
        plat += cyl(x,cy,2.8,1.8,6.8)
        plat -= cyl(x,cy,.82,1.65,6.15)
        m.vides[pied].extend([cyl(x,cy,1.1,-.2,2.1),M.cylinder(1.15,2.25,1.10,64).translate([x,cy,-.05])])
    for x in (-9.,8.):
        fente=boite([x-1.6,y-8,1.25],[x+1.6,y+8,2.66])
        plat -= fente
        m.vides[pied].append(fente)
    # Loger les rails et libérer la dépose. Le plan inférieur du pied reste fermé.
    m.vides[pied].append(plat.minkowski_sum(M.sphere(.23,12)) ^ boite([-25,-34,1.8],[22,34,11]))
    m.sauver("platine-amovible-fusible-"+repere,plat,m.ids[pied])
    m.sauver(NOMS[repere],volume,m.ids[pied])
