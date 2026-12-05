"""Générer les deux porte-antennes de parking et leur bride commune, en millimètres."""
import sys

import manifold3d as md
import mujoco as mj
import numpy as np

from butees_antennes import ICI, butee, exporter, lire
from butee_interieure import ergot

SIM = ICI.parent / 'simulation'
sys.path.insert(0, str(SIM))
from repli_antennes import repere_moyeu, BASE_TIGE, SUPPORTS, SUPPORTS_VERTICAUX, VIS_X, VIS_Y

M = md.Manifold


def tube_z(r, bas, haut):
    return M.cylinder(haut - bas, r, r, 64).translate([0, 0, bas])


def tube_y(r, bas, haut):
    return tube_z(r, bas, haut).rotate([-90, 0, 0])


def boite(a, b):
    return M.cube(np.subtract(b, a)).translate(a)


def renfort(a, ra, b, rb):
    return M.batch_hull([M.sphere(ra, 32).translate(a), M.sphere(rb, 32).translate(b)])


def bord_moyeu(point, rayon, z):
    return np.r_[rayon * point[:2] / np.linalg.norm(point[:2]), z]


def adaptateur_pollen(moyeu,interface,support):
    """Deux faces d'accouplement, entre le MG90S et le moyeu Pollen intact."""
    u,k=repere_moyeu(support)
    repere=np.c_[u,k]
    # La face d'entrée reprend l'empreinte du palonnier existant de Varshil.
    entree=moyeu ^ boite([-14,-14,-8.3],[14,14,0])
    embase=tube_z(8.7,-7.8,-7.4)
    appui=tube_z(7.7,.75,2.0).transform(repere)
    liaison=M.batch_hull([embase,appui])
    # La matière ajoutée reste derrière la face d'appui du moyeu original.
    liaison-=boite([-45,-45,-55],[45,45,.75]).transform(repere)
    liaison-=boite([-50,-50,-5.3],[50,50,45])
    sortie=interface+tube_z(2.85,-5.30,3.8)+tube_z(7.7,.75,3.8)
    piece=entree+ergot(support.butee)+liaison+sortie.transform(repere)
    # Accès frontal à la vis d'origine du servo, avant de poser le moyeu.
    piece-=tube_z(2.75,-55,-8.3)+tube_z(1.50,-8.3,12)
    piece-=tube_z(1.03,-8.,3.2).transform(repere)
    return piece


def produire(supports=SUPPORTS):
    for i, support in enumerate(supports.values()):
        axes, base = support.axes(), np.array(support.origine)
        repere = np.column_stack([axes, base])
        moyeu = lire(SIM / 'maillages' / f'pollen_antenna_body_{i}.stl')
        if supports is SUPPORTS_VERTICAUX:
            cote=('right','left')[i]
            interface=lire(SIM/'maillages'/f'antenna_interface_{cote}.stl')
            exporter(adaptateur_pollen(moyeu,interface,support),ICI/(support.fichier+'.stl'))
            continue
        tige = lire(SIM / 'maillages' / f'pollen_antenna_{i}.stl')
        demitour = np.diag([1., -1., -1.])
        tige = tige.transform(np.column_stack([demitour, -demitour @ BASE_TIGE]))
        alesage = (tube_y(3.12, -.02, 7.8) + tube_y(2.94, 7.7, 9.2) + tube_y(2.1, 9.1, 20)
                   + tige.scale([1.035, 1., 1.035]))
        brut = boite([-7.6, 4, -4.7], [7.6, 16, 4.7]) + tube_y(4.5, 1.5, 13)
        trous = M.batch_boolean([tube_z(1.15, -12, 12).translate([x, VIS_Y, 0]) for x in VIS_X], md.OpType.Add)
        usinage = alesage + trous
        bride = (brut - usinage) ^ boite([-10, -2, .12], [10, 20, 6])
        # La demi-lèvre arrière et l'épaulement avant retiennent l'embout d'origine.
        fond = (tube_y(3.65, -.75, .2) + boite([-2, -.5, -3.65], [2, 6, -1.5]))
        machoire = (brut + fond) ^ boite([-10, -2, -6], [10, 20, -.12])
        cible = base + axes @ [0., 10., -4.2]
        bras = renfort(bord_moyeu(cible, 8.15, -13.), 3.3, cible, 3.35)
        talon = np.array(support.talon)
        patin = renfort(bord_moyeu(talon, 7.6, -12.5), 2.7, talon, 3.1)
        # Puits hexagonaux accessibles par le dessous, même dans la naissance du bras.
        for x in VIS_X:
            ecrou = M.cylinder(31.9, 2.46, 2.46, 6).translate([x, VIS_Y, -35])
            usinage += ecrou
        rotor = (moyeu + bras + patin + machoire.transform(repere)) - usinage.transform(repere)
        exporter(rotor, ICI / (support.fichier + '.stl'))
        if i == 0 and supports is SUPPORTS:
            exporter(bride.translate([0., 0., -.12]), ICI / 'bride-antenne.stl')


def verifier():
    """Relire les STL livrés, contrôler la course utile et la touche de chaque talon."""
    modele = mj.MjModel.from_xml_path(str(SIM / 'reachy_105.xml'))
    data = mj.MjData(modele)
    mj.mj_forward(modele, data)
    arriere = lire(ICI / 'tete-arriere-dodo.stl')
    coque = arriere + lire(ICI.parent/'toit-flex/pollen_head_front.stl') + lire(ICI.parent/'toit-flex/pollen_head_mic.stl')
    pions = [butee(arriere, y) for y in (-45.3135, 42.9286)]
    for i, (cote, s) in enumerate(SUPPORTS.items()):
        repere = np.column_stack([s.axes(), s.origine])
        rotor = lire(ICI / (s.fichier + '.stl'))
        bride = lire(ICI / 'bride-antenne.stl').translate([0, 0, .12]).transform(repere)
        rotation = s.axes() @ np.diag([1., -1., -1.])
        tige = lire(SIM/'maillages'/f'pollen_antenna_{i}.stl').transform(
            np.column_stack([rotation, s.origine - rotation @ BASE_TIGE]))
        assert (tige ^ (bride + rotor)).volume() < .001
        mobile = rotor + bride + tige
        for x in VIS_X:
            ecrou = M.cylinder(1.6, 2.31, 2.31, 6).translate([0, 0, -4.7])
            vis = tube_z(1., -7.3, 4.7) + tube_z(1.95, 4.7, 6.7)
            metal = (vis + ecrou).translate([x, VIS_Y, 0]).transform(repere)
            assert (metal ^ (bride + rotor + tige)).volume() < .001
            mobile += metal
        ajouts = mobile - lire(SIM / 'maillages' / f'pollen_antenna_body_{i}.stl')
        b = modele.joint(cote + '_antenna').bodyid.item()
        pivot = np.column_stack([data.xmat[b].reshape(3, 3), 1000 * data.xpos[b]])
        sens = np.sign(s.butee)
        def place(angle):
            return ajouts.rotate([0., 0., angle]).transform(pivot)
        garde = 10.
        for deg in np.arange(-82., abs(s.butee), 1.):
            piece = place(sens * deg)
            assert piece.min_gap(pions[i], 1.) > .001, (cote, deg)
            garde = min(garde, piece.min_gap(coque, garde))
        assert garde > 3, (cote, garde)
        assert place(s.butee - sens * .05).min_gap(pions[i], .1) > .001
        assert place(s.butee + sens * .05).min_gap(pions[i], .1) < .001
        print(f'{cote} : coque {garde:.2f} mm (pas 1°), butée à {s.butee}° vérifiée.')


if __name__ == '__main__':
    produire()
    produire(SUPPORTS_VERTICAUX)
    verifier()
