"""Vue d'inspection du tronçon mobile JR, dans le repère du pied du prototype."""
from pathlib import Path

import mujoco as mj
import numpy as np

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "guide-jr"
PLATEAU = HERE.parent / "pollen-diy/etudes/henge-sous-roulement/rotation-dans-alesage/flanc-moteur/fixations/pieces/Plateau-guides-lacet.stl"

class GuideJR:
    def __init__(self):
        with np.load(ASSETS / "lacet.npz", allow_pickle=False) as archive:
            self.courbes = archive["points_mm"].astype(float) / 1000
            self.rayon = float(archive["rayon_mm"]) / 1000
            z_plateau = float(archive["z_plateau_mm"]) / 1000
        if self.courbes.shape[0] != 181 or not np.isfinite(self.courbes).all():
            raise ValueError("Courbes de lacet JR invalides")

        meshes = {p.name: p.read_bytes() for p in (ASSETS / "moteur.stl", ASSETS / "palonnier.stl",
                                                   ASSETS / "roulement.stl")}
        meshes["plateau.stl"] = PLATEAU.read_bytes()
        self.modele = mj.MjModel.from_xml_string(f"""
            <mujoco>
              <statistic center="0 0 .032" extent=".10"/>
              <visual><global fovy="42"/><map znear=".008"/>
                <headlight ambient=".45 .45 .45" diffuse=".6 .6 .6" specular=".12 .12 .12"/>
              </visual>
              <asset>
                <mesh name="plateau" file="plateau.stl" scale=".001 .001 .001"/>
                <mesh name="moteur" file="moteur.stl" scale=".001 .001 .001"/>
                <mesh name="palonnier" file="palonnier.stl" scale=".001 .001 .001"/>
                <mesh name="roulement" file="roulement.stl" scale=".001 .001 .001"/>
                <texture name="fond" type="skybox" builtin="gradient" rgb1=".19 .29 .36" rgb2=".06 .10 .14" width="32" height="192"/>
              </asset>
              <default><geom type="mesh" contype="0" conaffinity="0"/></default>
              <worldbody>
                <light pos=".12 -.1 .25" dir="-.5 .3 -1" castshadow="false"/>
                <geom mesh="roulement" rgba=".58 .66 .71 .52"/>
                <geom mesh="plateau" pos="0 0 {z_plateau}" rgba=".28 .46 .52 .80"/>
                <geom mesh="moteur" rgba=".12 .17 .21 1"/>
                <body name="rotation" mocap="true"><geom mesh="palonnier" rgba=".78 .80 .82 1"/></body>
              </worldbody>
            </mujoco>""", meshes)
        self.donnees = mj.MjData(self.modele)
        self.definir_lacet(0)

    def definir_lacet(self, angle):
        self.angle = angle
        demi = np.deg2rad(angle) / 2
        self.donnees.mocap_quat[0] = [np.cos(demi), 0, 0, np.sin(demi)]
        mj.mj_forward(self.modele, self.donnees)

    def afficher(self, scene):
        points = self.courbes[self.angle + 90]
        couleur = np.array([1., .42, .075, 1.], dtype=np.float32)
        axes, taille = np.eye(3).ravel(), np.zeros(3)
        for debut, fin in zip(points, points[1:]):
            geom = scene.geoms[scene.ngeom]
            mj.mjv_initGeom(geom, mj.mjtGeom.mjGEOM_CAPSULE, taille, debut, axes, couleur)
            mj.mjv_connector(geom, mj.mjtGeom.mjGEOM_CAPSULE, self.rayon, debut, fin)
            geom.emission = .26
            scene.ngeom += 1
