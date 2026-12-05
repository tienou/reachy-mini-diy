"""Comparer le dodo Pollen au DIY et essayer le déplacement interne des six pivots."""
import argparse
from pathlib import Path

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

from essai_fermeture import jouer_essai
from voix import HERE, MouvementVocal, repli_antennes


def charger(scene):
    modele = mj.MjModel.from_xml_path(str(scene))
    data = mj.MjData(modele)
    mj.mj_forward(modele, data)
    return modele, data


def photo(modele, data):
    from PIL import Image
    cam = mj.MjvCamera()
    cam.lookat[:] = [0, 0, .192]
    cam.distance, cam.elevation, cam.azimuth = .72, -7, 151
    with mj.Renderer(modele, height=440, width=450) as rendu:
        rendu.update_scene(data, camera=cam)
        return Image.fromarray(rendu.render().copy())


def contacts_coques(modele, data):
    charges = {}
    effort = np.zeros(6)
    for i, contact in enumerate(data.contact):
        noms = [modele.mesh(modele.geom_dataid[g]).name for g in contact.geom
                if modele.geom_type[g] == mj.mjtGeom.mjGEOM_MESH]
        if 'head_one_3dprint_collider_0' not in noms:
            continue
        mj.mj_contactForce(modele, data, i, effort)
        for nom in noms:
            if nom.startswith('body_top_3dprint_collider_') and effort[0] > .02:
                charges[nom] = charges.get(nom, 0.) + effort[0]
    return charges


def bornes_visibles(modele, data):
    bornes = []
    for g in range(modele.ngeom):
        if modele.geom_group[g] == 3 or modele.geom_type[g] != mj.mjtGeom.mjGEOM_MESH:
            continue
        k = modele.geom_dataid[g]
        debut = modele.mesh_vertadr[k]
        points = modele.mesh_vert[debut:debut+modele.mesh_vertnum[k]]
        monde = points @ data.geom_xmat[g].reshape(3, 3).T + data.geom_xpos[g]
        bornes.extend((monde.min(axis=0), monde.max(axis=0)))
    return 1000*np.array([np.min(bornes, axis=0), np.max(bornes, axis=0)])


def reference(depot, images):
    modele, data = charger(depot/'src/reachy_mini/descriptions/reachy_mini/mjcf/scene.xml')
    repere_initial = data.site('head').xmat.reshape(3, 3).copy()
    # Configuration neutre du SDK et repos du daemon, révision indiquée dans le rapport.
    neutre = [0, .52515185, -.66871035, .60670864, -.60671150, .66871480, -.52515865, -.1745, .1745]
    repos = [0, -.98481567, 1.26246619, -.24390295, .20555343, -1.23638852, 1.00322344, -3.05, 3.05]
    for cible in (np.zeros(9), neutre, repos):
        depart = data.ctrl.copy()
        for u in np.linspace(1/120, 1, 120):
            data.ctrl[:] = depart + u * (np.asarray(cible) - depart)
            mj.mj_step(modele, data, nstep=8)
        mj.mj_step(modele, data, nstep=1200)
        if images is not None and cible is neutre:
            images.append(photo(modele, data))
    modele.opt.disableactuator |= 1
    mj.mj_step(modele, data, nstep=1200)
    mj.mj_forward(modele, data)
    charges = contacts_coques(modele, data)
    assert charges and not np.any(data.actuator_force) and not np.any(data.warning.number)
    print("Pollen, moteurs coupés. Zones chargées (N)", {k: round(float(v), 2) for k, v in charges.items()})
    if images is not None:
        images.append(photo(modele, data))
    return data.site('head').xpos.copy(), data.site('head').xmat.reshape(3, 3) @ repere_initial.T


def essayer_deplacement(robot, position, rotation, dans_la_tete):
    # La coque garde sa pose. Un seul support est déplacé dans son repère local.
    axe = np.arange(-36, 37, 1.) / 1000
    dx, dz = np.meshgrid(axe, axe)
    decalages = np.stack((dx.ravel(), np.zeros(dx.size), dz.ravel()), axis=-1)
    possibles = np.ones(len(decalages), dtype=bool)
    origine = np.flatnonzero(np.all(decalages == 0, axis=1))[0]
    rotvec = Rotation.from_matrix(rotation).as_rotvec()
    trajet = position - robot.origine
    for u in np.linspace(0, 1, 51):
        rot = Rotation.from_rotvec(u*rotvec).as_matrix()
        ecarts = decalages @ rot.T if dans_la_tete else -decalages
        vecteurs = robot.origine + u*trajet + robot.points @ rot.T - robot.centres + ecarts[:, None, :]
        a = 2*np.sum(vecteurs*robot.bras, axis=-1)
        b = 2*np.sum(vecteurs*robot.tangentes, axis=-1)
        cos = (np.sum(vecteurs**2 + robot.bras**2, axis=-1) - .105**2) / np.hypot(a, b)
        phi, delta = np.arctan2(b, a), np.arccos(np.clip(cos, -1, 1))
        solutions = (np.stack((phi+delta, phi-delta)) + np.pi) % (2*np.pi) - np.pi
        # Branche utilisée par le pilote DIY au voisinage du neutre.
        angles = np.take_along_axis(solutions, np.argmin(abs(solutions), axis=0)[None], axis=0)[0]
        ok = (abs(cos) <= 1) & (angles >= robot.bounds[:, 0]) & (angles <= robot.bounds[:, 1])
        possibles &= ok.all(axis=1)
        if u == 1:
            print("Axes hors limites en position finale, platine actuelle", np.flatnonzero(~ok[origine])+1)
    candidats = decalages[possibles]*1000
    print(f"Positions admissibles en cinématique sur 51 poses : {len(candidats)} / {len(decalages)}")
    if len(candidats):
        print("Translation admissible la plus courte (mm)", candidats[np.argmin(np.linalg.norm(candidats, axis=1))])
    return candidats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("depot_pollen", type=Path)
    parser.add_argument("--image", type=Path)
    parser.add_argument("--volumes", action="store_true", help="mesurer les interférences des STL avec manifold3d")
    args = parser.parse_args()
    images = [] if args.image else None
    position, rotation = reference(args.depot_pollen, images)
    modele, data = charger(HERE/'reachy_105.xml')
    mouvement = MouvementVocal(modele, data)
    print("Écart au neutre DIY (mm)", np.round((position-mouvement.robot.origine)*1000, 1))
    for dans_la_tete in (False, True):
        print("Attaches dans la tête" if dans_la_tete else "Platine dans le corps")
        essayer_deplacement(mouvement.robot, position, rotation, dans_la_tete)
    decalage_tete = [-13, 0, 14]
    if args.volumes:
        from controle_fermeture import verifier_volumes
        verifier_volumes(modele, data, mouvement.robot, position, rotation, decalage_tete)
    modele_essai, data_essai = jouer_essai(args.depot_pollen, mouvement.robot, data, position,
                                           rotation, decalage_tete, repli_antennes)
    charges = contacts_coques(modele_essai, data_essai)
    print("Essai DIY sans piliers, zones en charge", {k: round(float(v), 2) for k, v in charges.items()})
    print("Essai DIY, centre après coupure (mm)", np.round(data_essai.site('head').xpos*1000, 1))
    for _ in range(120):
        mj.mj_step(modele_essai, data_essai, nstep=round(1/modele_essai.opt.timestep))
        mj.mj_forward(modele_essai, data_essai)
        if (len(contacts_coques(modele_essai, data_essai)) != 4 or
                np.any(data_essai.actuator_force) or np.any(data_essai.warning.number)):
            raise RuntimeError("Perte d'un appui ou d'un contrôle pendant le repos.")
    bornes = bornes_visibles(modele_essai, data_essai)
    print("Essai DIY, bornes XYZ des maillages visibles (mm)", np.round(bornes, 1))
    print("Essai DIY, dimensions XYZ (mm)", np.round(bornes[1]-bornes[0], 1))
    for i in range(500):
        mouvement.avancer(modele, data, "DODO" if i == 0 else None)
    assert mouvement.etat == "endormi" and mouvement.contacts_porteurs(data) == 4 and not np.any(data.actuator_force)
    print("DIY actuel, centre au repos (mm)", np.round(data.site('head').xpos*1000, 1))
    if args.image:
        from PIL import Image, ImageDraw, ImageFont
        images.append(photo(modele, data))
        images.append(photo(modele_essai, data_essai))
        planche = Image.new("RGB", (900, 956), "#162333")
        dessin = ImageDraw.Draw(planche)
        police = ImageFont.load_default(size=17)
        labels = ("Pollen | position active", "Pollen | en appui sur la coque",
                  "DIY 105 mm | quatre appuis actuels", "Essai DIY | fermeture sur la coque")
        for i, (vue, legende) in enumerate(zip(images, labels)):
            x, y = 450*(i % 2), 478*(i // 2)
            planche.paste(vue, (x, y))
            dessin.text((x+10, y+448), legende, font=police, fill="white")
        planche.save(args.image)


if __name__ == "__main__":
    main()
