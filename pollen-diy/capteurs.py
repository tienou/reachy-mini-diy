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


def pieces(originale, actives):
    radar=Emplacement(originale,0,135,18,28,13)
    lumiere=Emplacement(originale,-145,138,16,19,13)
    climat=Emplacement(originale,150,105,17,17,22)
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
    # Poche fermée côté composants. Le DHT22 nu est retenu par le couvercle
    # et une cale mousse. Les broches sortent vers le bas dans la poche.
    cadre=boite([0,-10,-18],[34,10,16])-boite([-1,-8.3,-16.3],[35,8.3,14.3])
    oreilles=[]; vis=[]
    for y in (-12,12):
        oreilles.append(axe(0,28,y,0,3))
        vis.append(axe(-1,5.4,y,0,1.04))
    cadre=(cadre+union(oreilles))-union(vis)
    fixer(climat,cadre)
    dos=boite([-1.8,-10,-18],[0,10,16])
    for y in (-12,12):
        dos+=axe(-1.8,0,y,0,3)
        dos-=axe(-2,.1,y,0,1.35)
    dos-=axe(-2,.1,0,-13,2.1)
    for z in (-6,0,6):
        # Fentes oblongues à bords arrondis, 10 x 1,2 mm.
        slot=M.batch_hull([axe(0,40,y,z,.6) for y in (-4.4,4.4)])
        ajour(climat,slot)
    reserves['DHT22']=climat.placer(boite([.25,-7.55,-14],[7.95,7.55,11.1]))
    reserves['couvercle DHT']=climat.placer(dos)
    supports=union(ajouts)
    fermee=(originale+supports)-union(amorces)
    ouverte=(originale+supports)-union(passages)
    return originale,fermee,ouverte,dos,reserves,(radar,lumiere,climat),ajouts
