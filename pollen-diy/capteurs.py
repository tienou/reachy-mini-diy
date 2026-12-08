"""Logements discrets des capteurs optionnels dans la coque Pollen."""
from scipy.spatial.transform import Rotation
from cao import boite, union, tube, M, np
class Emplacement:
    """Repère local : x sort de la coque, y est horizontal, z vertical."""
    def __init__(self, coque, angle, altitude, retrait, largeur, hauteur):
        self.rotation = Rotation.from_euler('z',angle,degrees=True).as_matrix()
        self.centre = np.array([0.,0.,altitude])
        paroi = coque.transform(self.inverse())
        sommet = paroi.ray_cast([100,0,0],[0,0,0])[0].position[0]
        self.centre += self.rotation[:,0]*(sommet-retrait)
        paroi = coque.transform(self.inverse())
        ys = np.linspace(-largeur,largeur,2*largeur+1)
        zs = np.linspace(-hauteur,hauteur,2*hauteur+1)
        # Extrusion déformée sur un échantillonnage de la vraie peau à 1 mm.
        # L'orientation des contours du pavé reste identique après déformation.
        self.profil = boite([-30,-largeur,-hauteur],[1,largeur,hauteur]).refine_to_length(1.25)
        from scipy.interpolate import RegularGridInterpolator
        carte = [[paroi.ray_cast([60,y,z],[-10,y,z])[0].position[0]
                  for z in zs] for y in ys]
        self.profondeur = RegularGridInterpolator((ys,zs),carte,bounds_error=False,fill_value=None)

    def peau(self, epaisseur):
        def courber(points):
            p = points.copy()
            fraction = (p[:,0]+30)/31
            p[:,0] = -30 + fraction*(30+self.profondeur(p[:,1:])-epaisseur)
            return p
        return self.profil.warp_batch(courber)

    def inverse(self):
        r=self.rotation.T
        return np.column_stack((r,-r@self.centre))

    def placer(self,objet):
        return objet.transform(np.column_stack((self.rotation,self.centre)))


def axe(x0,x1,y,z,r):
    return tube([x0,y,z],[x1,y,z],r)


# Repère de fabrication au neutre. Le fond de la cassette est à 12,8 mm
# en retrait du point le plus intérieur des neuf relevés sur la coque.
FIXATIONS_DHT = ((-15.1, 9.0), (15.95, -10.0))


def placer_dht22(piece):
    rotation = Rotation.from_euler("z", -50, degrees=True).as_matrix()
    origine = rotation @ np.array([62.047143827, 0., 110.])
    return piece.transform(np.column_stack((rotation, origine)))


def vis_dht22():
    return placer_dht22(union([
        axe(-1.85, 0, y, z, 2.1) + axe(0, 6, y, z, 1)
        for y, z in FIXATIONS_DHT
    ]))


def cassette_dht22(climat):
    """Cassette horizontale, couvercle démontable et évents du flanc avant."""
    cadre = boite([2,-18.25,-11.6], [38,17.4,11.6]) - boite([1,-16.45,-9.8], [39,15.6,9.8])
    dos = boite([0,-18.25,-11.6], [2,17.4,11.6])
    for y, z in FIXATIONS_DHT:
        cadre += axe(2,38,y,z,2.65)
        dos += axe(0,2,y,z,2.65)
    # Quatre bords guident le capteur. Le large côté ajouré regarde la grille.
    for ya, yb in [(-16.7,-10.9), (14.9,16.3)]:
        cadre += boite([3.5,ya,5.1], [11,yb,7.3])
    for za, zb in [(-10.15,-7.15), (7.15,10.15)]:
        cadre += boite([10.3,-7,za], [38,11,zb])
    for za, zb in [(-10.15,-7.9), (7.9,10.15)]:
        cadre += boite([2,-8,za], [10.5,11,zb])
    for y, z in FIXATIONS_DHT:
        cadre -= axe(1,8,y,z,.825)
        dos -= axe(-1,4,y,z,1.15)
    dos -= axe(-1,4,-11.8,0,4.8)
    cadre = placer_dht22(cadre) ^ climat.placer(climat.peau(.65))
    fentes = [placer_dht22(M.batch_hull([axe(1,45,y,z,.6) for y in (-4.4,4.4)]))
              for z in (-4.,0.,4.)]
    capteur = placer_dht22(boite([2.35,-10.55,-7.55], [10.05,14.55,7.55]))
    return cadre, fentes, dos, capteur


def pieces(originale, actives):
    radar=Emplacement(originale,0,135,18,28,13)
    lumiere=Emplacement(originale,-145,138,16,19,13)
    climat=Emplacement(originale,-50,110,16,20,14)
    actives_rep = {r for nom,r in [("ld2450",radar),("ltr303",lumiere),("dht22",climat)] if nom in actives}
    ajouts=[]; passages=[]; amorces=[]; reserves={}
    def fixer(rep,objet):
        if rep in actives_rep: ajouts.append(rep.placer(objet ^ rep.peau(1.0)))
    def ajour(rep,outil):
        if rep not in actives_rep: return
        passages.append(rep.placer(outil))
        amorces.append(rep.placer(outil ^ rep.peau(.65)))

    # Radar : le PCB entre verticalement dans deux rainures basses. Une bride
    # élastique amovible s'accroche dans les deux œillets latéraux.
    bords=[]
    for signe in (-1,1):
        y=signe*16
        bords.append(boite([5,y-2,-9.6],[27,y+2,-7.7]))
        bords.append(boite([5,y-2,-9],[6.6,y+2,-5.7]))
        bords.append(boite([8.7,y-2,-9],[27,y+2,-5.7]))
        y=signe*24
        patte=boite([3,y-1.6,-7],[27,y+1.6,2])
        patte-=boite([5,y-2,-5],[9,y+2,-1])
        bords.append(patte)
    fixer(radar,union(bords))
    reserves['LD2450']=radar.placer(boite([1,-22,-7.5],[9,22,7.5]))
    # Le boîtier complet ci-dessus est conservateur aux appuis. Réserver aussi
    # un départ latéral pour la prise, hors de la zone rayonnante.
    reserves['prise radar']=radar.placer(boite([-4,19,2.4],[5,33,8.4]))
    plots=[]
    for y in (-10.16,10.16):
        for z in (-6.35,6.35):
            plots.append(axe(5,30,y,z,2.4)-axe(4,10.4,y,z,1.05))
    fixer(lumiere,union(plots))
    # Centre optique U1 = (12,70 ; 8,89) dans le plan Adafruit.
    ajour(lumiere,axe(6,35,0,0,1.4))
    reserves['LTR-303']=lumiere.placer(boite([3.4,-12.7,-8.9],[8.2,12.7,8.9]))
    reserves['prise LTR']=lumiere.placer(boite([4,12.7,-3],[9,22,3]))
    cadre, fentes, dos, capteur = cassette_dht22(climat)
    if climat in actives_rep:
        ajouts.append(cadre)
        passages.extend(fentes)
        amorces.extend(fente ^ climat.placer(climat.peau(.65)) for fente in fentes)
    reserves['DHT22'] = capteur
    reserves['couvercle DHT'] = placer_dht22(dos)
    supports=union(ajouts)
    fermee=(originale+supports)-union(amorces)
    ouverte=(originale+supports)-union(passages)
    return originale,fermee,ouverte,dos,reserves,(radar,lumiere,climat),ajouts
