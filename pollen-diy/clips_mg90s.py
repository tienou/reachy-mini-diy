"""Guides ouverts pour un cordon JR, dans le repère du corps au neutre (mm)."""
import numpy as np
from manifold3d import CrossSection
from cao import M, boite

# Sortie, support, point du tracé livré, angle autour du fil et distance à l'appui.
EMPLACEMENTS = (
    ("S1", "platine_henge_servo", 94, 110, 7.718),
    ("S2", "body_down_3dprint", 180, 340, 9.6445),
    ("S5", "platine_henge_servo", 115, 210, 6.921),
    ("S6", "platine_henge_servo", 102, 130, 5.4507),
)


def guides_montes(traces):
    trajets = {r["vers"]: np.array(r["points_mm"]) for r in traces}
    for servo, support, i, angle, profondeur in EMPLACEMENTS:
        p = trajets[servo]
        axe = p[i+2] - p[i-2]
        axe /= np.linalg.norm(axe)
        v = np.cross(axe, [0,0,1.])
        v /= np.linalg.norm(v)
        a = np.radians(angle)
        normal = v*np.cos(a) + np.cross(axe,v)*np.sin(a)
        yield servo, support, guide(p[i], axe, normal, profondeur)



def guide(centre, tangente, vers_coque, profondeur):
    axe = np.asarray(tangente, dtype=float)
    axe = axe / np.linalg.norm(axe)
    haut = -np.asarray(vers_coque, dtype=float)
    haut -= (haut @ axe) * axe
    haut /= np.linalg.norm(haut)
    travers = np.cross(haut, axe)
    # Section de 260 degrés, ouverte sur 4,14 mm. Le cordon se pose de côté.
    angles = np.radians(np.linspace(140, 400, 53))
    arc = np.column_stack([np.cos(angles), np.sin(angles)])
    section = CrossSection([np.vstack([4.3*arc, 2.7*arc[::-1]])])
    repere = np.column_stack([travers, haut, axe, np.asarray(centre) - 2.5*axe])
    selle = section.extrude(5).transform(repere)
    epaulement = boite([-2.4,-1.5,-4.1], [2.4,1.5,-3.15])
    patin = M.sphere(1.9,24).translate([0,0,-profondeur+.4])
    racine = M.batch_hull([epaulement, patin])
    return selle + racine.transform(np.column_stack([axe,travers,haut,centre]))
