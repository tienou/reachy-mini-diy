"""Butée d'antenne dans le logement du MG90S, repère local de son axe (mm)."""
import manifold3d as md
import numpy as np


def secteur(r1,r2,z1,z2,debut,fin):
    # Faces d'arrêt radiales et planes, indépendantes du pas de facettisation.
    angles=np.deg2rad(np.linspace(debut,fin,1+int(np.ceil((fin-debut)/2))))
    arc=np.column_stack([np.cos(angles),np.sin(angles)])
    contour=np.vstack([r2*arc,r1*arc[::-1]])
    return md.CrossSection([contour]).extrude(z2-z1).translate([0,0,z1])


def ergot(angle_dodo):
    # Sous le moyeu noir Ø22, au-delà du palonnier Ø17,4.
    moyen=90.-angle_dodo
    return secteur(9.05,10.95,-6.5,6.,moyen-12.,moyen+12.)


def butee_interieure(angle_dodo):
    debut,fin=(58.,78.) if angle_dodo<0 else (102.,122.)
    return secteur(8.95,13.,3.4,8.35,debut,fin)
