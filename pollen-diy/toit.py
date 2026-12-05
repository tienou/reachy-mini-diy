"""Transposer les conduits et fixations de la Flex sur les trois pièces officielles."""
from math import cos, sin, radians
from scipy.optimize import brentq
from cao import boite, cyl, tube, union, np
PANNEAUX=("head_back_3dprint","head_front_3dprint","head_mic_3dprint")
Z = 257.1   # Face acoustique (côté logo). Composants dessous.
CX = -3.1
PORTS = [(-21.993,-22.008),(22.010,-21.974),(22.010,21.997),(-21.993,22.008)]
FIXATIONS = [(0,-31.25),(-27.063,15.625),(27.063,15.625)]
LONGUEUR = 15.075  # Conserve aussi le carré extérieur de 44 mm malgré la courbure.
JOINT = 0.6
AMORCE = 1.8
R = 1.25


def sous_peau(solide, coque, sortie):
    """Terminer le manchon dans la paroi, 0,85 mm sous son plan tangent."""
    x,y=sortie[:2]
    h=coque.ray_cast([x,y,285],[x,y,245])[0]
    normal=np.asarray(h.normal)
    if normal[2] < .45:
        raise ValueError(f"Normale du toit inattendue à {sortie}")
    hauteur=np.dot(normal,h.position)-.85
    return solide.trim_by_plane(-normal,-hauteur)

def passage(x,y,coque):
    pied = np.array([x+CX,y,Z])
    coude = pied + [0,0,AMORCE]
    def mesure(angle):
        direction = np.array([sin(radians(angle)),0,cos(radians(angle))])
        hits = coque.ray_cast(coude+direction*35,coude)
        return direction, np.array(hits[0].position)
    def ecart(angle):
        return np.linalg.norm(mesure(angle)[1]-coude)+AMORCE-LONGUEUR
    # À l'arrière le débouché est sur le couvercle central, à l'avant sur le front.
    angle=brentq(ecart,0,65)
    v,sortie=mesure(angle)
    # Coude à section continue ; face inférieure plane pour un joint découpé.
    def canal(r):
        from cao import M
        arrondi=M.sphere(r,64).translate(coude)
        return union([tube(coude,sortie+v*12,r),arrondi,cyl(*pied[:2],r,Z-1,coude[2])])
    enveloppe=sous_peau(canal(2.85),coque,sortie)-boite([-80,-80,240],[80,80,Z+JOINT])
    return pied,coude,sortie,v,enveloppe,canal(R)


def generer(originaux):
    coque=union(originaux[n] for n in PANNEAUX)
    # Marge au bord du PCB et sur sa face équipée. Le connecteur est côté +Y.
    bord=cyl(CX,0,36.65,Z-3.6,Z+0.35)-cyl(CX,0,25.8,Z-4,Z+1)
    prise=boite([CX-8.5,26.8,Z-4.9],[CX+8.5,37,Z])
    poche=bord+prise
    pieces=dict(originaux)
    for n in PANNEAUX:
        pieces[n]=pieces[n]-poche
    capot,avant=PANNEAUX[2],PANNEAUX[1]
    # Trois appuis solidaires du couvercle amovible. Les deux bras passent
    # sous la jonction des coques ; aucune vis ne traverse la surface externe.
    supports=[]
    pilotes=[]
    for dx,y in FIXATIONS:
        x=CX+dx
        racine=CX+np.clip(dx,-9,9)
        supports.append(sous_peau(cyl(racine,y,3.3,Z+1.6,282),coque,(racine,y)))
        supports.append(cyl(x,y,3.2,Z,Z+5.0))
        supports.append(boite([min(x,racine)-1,y-2.65,Z+1.9],
                              [max(x,racine)+1,y+2.65,Z+4.9]))
        pilotes.append(cyl(x,y,1.19,Z-1,Z+4.35))
    pieces[capot]=(pieces[capot]+union(supports))-union(pilotes)
    conduits=[]
    arriere_manchons=[]
    for x,y in PORTS:
        pied,coude,sortie,v,manchon,alesage=passage(x,y,coque)
        panneau=avant if x>0 else capot
        pieces[panneau]=pieces[panneau]+manchon
        for n in PANNEAUX:
            pieces[n]=pieces[n]-alesage
        if x<0:
            arriere_manchons.append(manchon)
        conduits.append((pied,coude,sortie,v))
    for n in (avant,PANNEAUX[0]):
        # Dégager les lèvres intérieures à la traversée des bras.
        pieces[n]=pieces[n]-(union(supports)+union(arriere_manchons))
    return pieces,conduits

CY_CORE=3.
Z_CORE=251.8
def reprises(pieces, guide_nappe):
    arriere,avant=PANNEAUX[:2]
    # Deux vis depuis le dessous du PCB dans les bossages de la coque arrière.
    # Les coins avant glissent dans deux fourches à la fermeture de la façade.
    x=CX-31.25
    for y in (CY_CORE-22.1,CY_CORE+22.1):
        pilier=cyl(x,y,3.15,Z_CORE,Z_CORE+3.45)
        # Extrémité arrière à l'intérieur de la peau, même dans la pente du toit.
        bras=boite([-43.7,y-2.5,Z_CORE+.1],[x+1,y+2.5,Z_CORE+3])
        # Une coupe oblique suit la pente du dos.
        bras=bras.trim_by_plane([1,0,-.63],(-42.75-.63*Z_CORE)/np.hypot(1,.63))
        pieces[arriere]=(pieces[arriere]+pilier+bras)-cyl(x,y,1.18,Z_CORE-.1,Z_CORE+2.95)
        bas=Z_CORE-1.51
        haut=Z_CORE
        coin=CX+35.25
        fourche=boite([coin-1.8,y-2.2,bas-1.9],[38.3,y+2.2,haut+1.95])
        fourche-=boite([coin-4,y-3,bas-.3],[coin+.45,y+3,haut+.3])
        pieces[avant]=pieces[avant]+fourche
    pieces[arriere]=pieces[arriere]+guide_nappe
    return pieces
