"""Selles de câblage pour colliers de 2,5 mm. Repère du torse au neutre, en mm."""
import numpy as np
from manifold3d import CrossSection
from cao import M, boite


def profils(centre, axe, normale, profondeur, rayon):
    """Solide imprimé, passage de la sangle et réservation de montage (tête incluse)."""
    axe = np.array(axe,dtype=float)
    axe /= np.linalg.norm(axe)
    haut = -np.array(normale,dtype=float)
    haut -= (haut@axe)*axe
    haut /= np.linalg.norm(haut)
    travers = np.cross(haut,axe)
    repere = np.column_stack([axe,travers,haut,centre])
    r = rayon+.85
    arc = np.radians(np.linspace(155,385,47))
    cercle = np.column_stack([np.cos(arc),np.sin(arc)])
    section = CrossSection([np.vstack([(r+1.6)*cercle,r*cercle[::-1]])])
    berceau = section.extrude(5.4).transform([[0,0,1,-2.7],[1,0,0,0],[0,1,0,0]])
    bloc = boite([-2.7,-2.15,-r-4.1],[2.7,2.15,-r-.28])
    ancrage = M.batch_hull([bloc,M.sphere(1.95,32).translate([0,0,-profondeur+.4])])
    fente = boite([-1.65,-r-2,-r-2.95],[1.65,r+2,-r-1.45])
    guide = berceau+ancrage-fente
    # Volume assemblé conservateur, avec la tête du collier sur le dessus.
    enveloppe = boite([-1.5,-r-1.45,-r-2.95],[1.5,r+1.45,rayon+1.2])
    tete = boite([-2.65,-2.65,rayon+.25],[2.65,2.65,rayon+4.75])
    return tuple(s.transform(repere) for s in (guide,fente,enveloppe+tete))

def clip_ouvert(centre, axe, normale, profondeur, rayon, jeu_radial=.80):
    """Clip latéral à ouverture plus étroite que le diamètre du faisceau."""
    haut = -np.asarray(normale)
    travers = np.cross(haut, axe)
    r = rayon + jeu_radial
    angle = np.degrees(np.arcsin(.90 * rayon/r))
    arc = np.radians(np.linspace(90+angle,450-angle,58))
    c = np.column_stack([np.cos(arc),np.sin(arc)])
    section = CrossSection([np.vstack([(r+1.35)*c, r*c[::-1]])])
    berceau = section.extrude(3.6).transform([[0,0,1,-1.8],[1,0,0,0],[0,1,0,0]])
    bloc = boite([-1.65,-1.35,-r-1.6],[1.65,1.35,-r-.5])
    pied = M.batch_hull([bloc, M.sphere(1.95,32).translate([0,0,-profondeur+.4])])
    guide = (berceau+pied).transform(np.column_stack([axe,travers,haut,centre]))
    return guide, M(), M()


# Branche, support, point du tracé, angle du pied autour du câble, profondeur en mm.
EMPLACEMENTS = (
    ("F2 sortie", "Q2", "contreplaque_henge_servo", 188, 144, 6.1176),
    ("Q2", "bornier", "contreplaque_henge_servo", 139, 48, 16.29368),
    ("Pi USB", "USB Servo", "contreplaque_henge_servo", 130, 312, 15.25342),
    ("GPIO", "radar", "contreplaque_henge_servo", 141, 138, 15.5232),
)


def retenues_montees(traces):
    trajets = {(r["de"], r["vers"]): r for r in traces}
    for de, vers, hote, i, angle, profondeur in EMPLACEMENTS:
        trace = trajets[de, vers]
        p = np.asarray(trace["points_mm"])
        i = trace.get("indice_retenue", i)
        axe = p[i+2] - p[i-2]
        axe /= np.linalg.norm(axe)
        v = np.cross(axe, [0., 0., 1.])
        if np.linalg.norm(v) < 1e-8:
            v = np.cross(axe, [0., 1., 0.])
        v /= np.linalg.norm(v)
        a = np.radians(angle)
        normale = v * np.cos(a) + np.cross(axe, v) * np.sin(a)
        args = (p[i], axe, normale, profondeur, trace["rayon_enveloppe_mm"])
        if vers == "USB Servo":
            formes = profils(*args)
        else:
            formes = clip_ouvert(*args, jeu_radial=.88 if de == "Q2" else .80)
        yield de, vers, hote, p[i], formes
