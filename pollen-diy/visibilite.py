"""Pourcentage de surface apparente des deux verres, par projection orthographique."""
import numpy as np
import mujoco as mj


def mesurer_yeux(modele, poses, azimut=180., elevation=0.):
    d = mj.MjData(modele)
    # Segmentation opaque des deux verres. Le deuxième rendu de chaque pose
    # donne le disque entier avec exactement la même caméra.
    noms = ('big_lens_d40', 'small_lens_d30')
    ids = [next(i for i in range(modele.ngeom) if modele.geom_dataid[i] >= 0
                and modele.mesh(modele.geom_dataid[i]).name == nom) for nom in noms]
    mats = modele.geom_matid[ids]
    couleurs = modele.mat_rgba[mats].copy()
    groupes = modele.geom_group[ids].copy()
    opt = mj.MjvOption()
    opt.sitegroup[:] = 0
    cam = mj.MjvCamera()
    cam.lookat[:] = [0., 0., .190]
    cam.distance, cam.elevation, cam.azimuth, cam.orthographic = .8, elevation, azimut, 1
    mesures = []
    try:
        modele.geom_group[ids] = 5
        modele.mat_rgba[mats, 3] = 1.
        with mj.Renderer(modele, height=440, width=440) as rendu:
            rendu.enable_segmentation_rendering()
            def disques(isoles):
                opt.geomgroup[:] = [0,0,0,0,0,1] if isoles else [1,1,1,0,0,1]
                rendu.update_scene(d, camera=cam, scene_option=opt)
                for c in rendu.scene.camera:
                    c.orthographic = 1
                    c.frustum_bottom, c.frustum_top = -.085, .085
                seg = rendu.render()
                return np.array([np.count_nonzero((seg[:,:,0] == i) &
                                 (seg[:,:,1] == int(mj.mjtObj.mjOBJ_GEOM))) for i in ids])
            for q in poses:
                d.qpos[:] = q
                mj.mj_forward(modele, d)
                entier = disques(True)
                if min(entier) == 0:
                    raise ValueError('Un verre sort du champ de mesure')
                mesures.append(dict(zip(noms, (100 * disques(False) / entier).round(1).tolist())))
    finally:
        modele.geom_group[ids] = groupes
        modele.mat_rgba[mats] = couleurs
    return mesures
