"""Afficheur du petit œil, dans le repère mobile du site head (millimètres)."""
import math

import mujoco as mj
import numpy as np

from gestes import HERE


DOSSIER = HERE.parent / "impression-mm" / "communes" / "oeil-c3"
SUPPORTS = ("Support-oeil-C3.stl", "Pont-oeil-C3.stl")
CENTRE = np.array([0., 32.5, 52.5])
FACE = np.array([[0., 0., 1.], [1., 0., 0.], [0., 1., 0.]])
ANGLE = math.radians(-75)
CARTE = FACE @ np.array([[math.cos(ANGLE), -math.sin(ANGLE), 0.],
                         [math.sin(ANGLE), math.cos(ANGLE), 0.], [0., 0., 1.]])


def ajouter_module(spec):
    tete = spec.body("xl_330")
    site = spec.site("head")
    axes = np.empty(9)
    mj.mju_quat2Mat(axes, site.quat)
    axes = axes.reshape(3, 3)
    for geom in tete.geoms:
        if geom.meshname in ("lens_cap_d30_3dprint", "small_lens_d30"):
            geom.group = 4

    def poser(nom, centre, couleur, orientation=CARTE, **options):
        quaternion = np.empty(4)
        mj.mju_mat2Quat(quaternion, (axes @ orientation).ravel())
        position = site.pos + axes @ (CENTRE + CARTE @ centre) / 1000
        tete.add_geom(name=nom, pos=position, quat=quaternion, rgba=couleur, group=1,
                      mass=0., contype=0, conaffinity=0, **options)

    noir = [.038, .044, .055, 1.]
    for nom, fichier, z, orientation, couleur in (
        ("support_c3", DOSSIER / SUPPORTS[0], 39., CARTE @ np.diag([1., -1., -1.]), noir),
        ("pont_c3", DOSSIER / SUPPORTS[1], 18.49, CARTE, noir),
        ("carte_c3", HERE / "atelier/oeil/carte.stl", 0., CARTE, [.06, .17, .18, 1.]),
    ):
        spec.add_mesh(name=nom, file=str(fichier), scale=[.001]*3)
        poser(nom, [0, 0, z], couleur, orientation, type=mj.mjtGeom.mjGEOM_MESH, meshname=nom)
    poser("verre_c3", [0, 0, 39.5], [.65, .82, .96, .08],
          type=mj.mjtGeom.mjGEOM_CYLINDER, size=[.01475, .0005, 0])
    poser("lcd_c3", [0, 0, 27.35], [.009, .014, .022, 1.],
          type=mj.mjtGeom.mjGEOM_CYLINDER, size=[.0101, .00115, 0])
    poser("fiche_c3", [0, -22.95, 23], noir, type=mj.mjtGeom.mjGEOM_BOX,
          size=[.006, .010, .0035])


def pieces_oeil(modele, donnees):
    # Les STL sont orientés pour le tranchage. Retrouver leur pose avant le
    # recentrage automatique de MuJoCo sur le centre d'inertie.
    resultat = []
    for nom, fichier in zip(("support_c3", "pont_c3"), SUPPORTS, strict=True):
        geom = donnees.geom(nom)
        mesh = modele.mesh(nom)
        axes = np.empty(9)
        mj.mju_quat2Mat(axes, modele.mesh_quat[mesh.id])
        rotation = geom.xmat.reshape(3, 3) @ axes.reshape(3, 3).T
        position = geom.xpos - rotation @ modele.mesh_pos[mesh.id]
        pose = dict(rotation=rotation.tolist(), position=(position*1000).tolist())
        resultat.append(dict(nom=fichier, poses=[pose], quantite=1, mm=1.))
    return resultat


def afficher_yeux(scene, modele, donnees, mode, temps, nombre):
    """Aperçu du regard. Les deux dalles ont la même surface active."""
    if mj.mj_name2id(modele, mj.mjtObj.mjOBJ_GEOM, "duo_cam") >= 0:
        # Le maillage mécanique décrit le barillet. Distinguer sa lentille
        # derrière le pont noir sans ajouter une vitre au-dessus du capteur.
        tete = donnees.site("head")
        repere = tete.xmat.reshape(3, 3)
        for rayon, profondeur, couleur in (
            (5.25, 40.749, (.055, .084, .11)),
            (1.98, 40.849, (.105, .135, .156)),
            (1.48, 40.909, (.018, .027, .039)),
        ):
            geom = scene.geoms[scene.ngeom]
            taille = np.array([.12, rayon, rayon]) / 1000
            pos = tete.xpos + repere @ [profondeur, 0., 52.5] / 1000
            mj.mjv_initGeom(geom, mj.mjtGeom.mjGEOM_ELLIPSOID, taille, pos,
                            repere.ravel(), np.array([*couleur, 1.], np.float32))
            scene.ngeom += 1
        if nombre == 2:
            dessiner_iris(scene, donnees, mode, temps, -32.5, diametre=17.)
        if nombre:
            diametre = 17. * 29.5 / 39. if nombre == 2 else 15.4
            dessiner_iris(scene, donnees, mode, temps, 32.5, diametre=diametre)
        return
    if nombre == 2:
        for geom in scene.geoms[:scene.ngeom]:
            if geom.objtype != mj.mjtObj.mjOBJ_GEOM:
                continue
            ident = modele.geom_dataid[geom.objid]
            if (ident >= 0 and modele.mesh(ident).name in ("big_lens_d40", "lens_cap_d40_3dprint")
                    or geom.objid == modele.geom("ov4689_camera").id):
                geom.rgba[3] = 0.
                geom.transparent = 1
        tete = donnees.site("head")
        repere = tete.xmat.reshape(3, 3)
        axes = (repere @ FACE).ravel()
        for x, y, rayon, profondeur, couleur in (
            (27.35, -32.5, 19.7, 1.15, (.009, .014, .022)),
            (37.95, 0, 9.55, 3.55, (.038, .044, .055)),
            (41.64, 0, 7., .16, (.025, .031, .042)),
            (41.80, 0, 2.8, .14, (.07, .14, .18)),
            (41.96, -.8, .64, .06, (.39, .60, .70)),
        ):
            geom = scene.geoms[scene.ngeom]
            pos = tete.xpos + repere @ [x, y, 52.5] / 1000
            taille = np.array([rayon, profondeur, 0.]) / 1000
            mj.mjv_initGeom(geom, mj.mjtGeom.mjGEOM_CYLINDER, taille, pos, axes,
                            np.array([*couleur, 1.], np.float32))
            scene.ngeom += 1
        dessiner_iris(scene, donnees, mode, temps, -32.5, diametre=17.)
        dessiner_iris(scene, donnees, mode, temps, 32.5, diametre=17. * 29.5 / 39.)
    elif nombre:
        dessiner_iris(scene, donnees, mode, temps, 32.5)


def dessiner_iris(scene, donnees, mode, temps, lateral, profondeur=28.54, *, diametre=15.4):
    """Dessiner sur le plan de la dalle afin de respecter les occultations en 3D."""
    if mode == "endormi":
        return
    tete = donnees.site("head")
    repere = tete.xmat.reshape(3, 3)
    axes = (repere @ FACE).ravel()
    centre = tete.xpos + repere @ [profondeur, lateral, 52.5] / 1000
    phase = temps % 5.3
    ouverture = 1 - .93 * math.exp(-((phase - 4.9) / .094)**2)
    if mode in ("CALME", "TRISTESSE", "endormissement"):
        ouverture *= .64
    echelle = diametre / 15.4
    # L'iris de 17 mm doit rester dans la zone active de 18 mm.
    course = min(1., (9. - diametre / 2 - .08) / math.hypot(.62, .32))
    x = course * .62 * math.sin(temps * 1.52)
    y = course * .32 * math.sin(temps * 2.24)

    def point(u, v, profondeur):
        return centre + repere @ [profondeur, x+u*echelle, (y+v*echelle)*ouverture] / 1000

    def disque(u, v, rayon, couleur, profondeur):
        geom = scene.geoms[scene.ngeom]
        taille = np.array([rayon*echelle, rayon*echelle*ouverture, .015]) / 1000
        mj.mjv_initGeom(geom, mj.mjtGeom.mjGEOM_ELLIPSOID, taille,
                        point(u, v, profondeur), axes, np.array([*couleur, 1.], np.float32))
        geom.emission = .85
        geom.specular = 0.
        scene.ngeom += 1

    blanc = (.91, .99, 1.)
    pupille = 3.65 + .28 * math.sin(temps * 2.8)
    if mode in ("SURPRISE", "PEUR", "OUPS"):
        pupille = 2.5
    disque(0, 0, 7.7, (.06, .36, .60), .02)
    disque(0, 0, 7.1, (.28, .79, .98), .06)
    disque(0, .35, 6.35, (.11, .59, .87), .10)
    disque(0, .85, 5.55, (.06, .40, .72), .14)
    disque(0, 0, pupille, (.005, .017, .045), .18)
    disque(-2.8, 3., 1.23, blanc, .22)
    disque(2.4, -2.6, .48, blanc, .22)
    # Symboles centrés dans la pupille, à l'échelle de l'écran de 18 mm.
    if mode == "AFFECTION":
        t = np.linspace(0, 2*math.pi, 48)
        courbe = np.c_[2*np.sin(t)**3, (13*np.cos(t)-5*np.cos(2*t)-2*np.cos(3*t)-np.cos(4*t))/8]
        for u, v in courbe:
            disque(u, v, .38, (1., .42, .53), .26)
    elif mode in ("JOIE", "FIERTE", "RIRE"):
        for u in np.linspace(-2, 2, 17):
            disque(u, 0, .28, blanc, .26)
            disque(0, u, .28, blanc, .26)
        disque(0, 0, .76, blanc, .28)
    elif mode in ("PENSE", "CURIOSITE"):
        for i in range(3):
            disque((i-1)*1.65, .45*math.sin(temps*8-i), .46, blanc, .26)
