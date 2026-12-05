"""Faire jouer et vérifier la position neutre et le geste « oui » dans MuJoCo."""
import argparse
import sys
import time
from contextlib import ExitStack
from pathlib import Path

import mujoco as mj
import numpy as np


HERE = Path(sys._MEIPASS)/"simulation" if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
PLATEAUX = [(0.8, 0), (1.45, 10), (1.75, 10), (2.4, 0), (2.75, 0),
            (3.4, 10), (3.7, 10), (4.35, 0), (5.0, 0)]


def consigne(t, plateaux=PLATEAUX):
    debut, ancien = 0, 0
    for fin, angle in plateaux:
        if t <= fin:
            u = (t - debut) / (fin - debut)
            return ancien + (angle - ancien) * u**3 * (10 - 15*u + 6*u*u)
        debut, ancien = fin, angle
    return 0


class Plateforme:
    def __init__(self, m, d):
        names = [f"stewart_{i}" for i in range(1, 7)]
        self.ctrl = [m.actuator(n).id for n in names]
        self.bounds = m.actuator_ctrlrange[self.ctrl]
        pivot = np.array([d.joint(n).xanchor.copy() for n in names])
        axis = np.array([d.joint(n).xaxis.copy() for n in names])
        self.bas = [m.site(f"rotule_{i}_bas").id for i in range(1, 7)]
        self.haut = [m.site(f"rotule_{i}_haut").id for i in range(1, 7)]
        self.ancrages = [m.site(f"closing_{i}_2").id for i in range(1, 6)]
        self.head = m.site("head").id
        self.origine = d.site_xpos[self.head].copy()
        self.rotation = d.site_xmat[self.head].reshape(3, 3).copy()
        low = d.site_xpos[self.bas]
        self.points = self.attaches(d) - self.origine
        self.fermeture = mj.mj_name2id(m, mj.mjtObj.mjOBJ_NUMERIC, "neutre_coque_mm") >= 0
        if self.fermeture:
            self.origine = m.numeric("neutre_coque_mm").data.copy()/1000
            self.repos = m.numeric("repos_coque_mm").data.copy()/1000
            self.tangage_repos = float(m.numeric("tangage_coque_deg").data[0])
        offset = low - pivot
        self.centres = pivot + np.sum(offset * axis, axis=1)[:, None] * axis
        self.bras = low - self.centres
        self.tangentes = np.cross(axis, self.bras)

    def attaches(self, d):
        return np.vstack((d.site_xpos[self.ancrages], d.joint("passive_7").xanchor))

    def angles(self, pitch, hauteur_mm=0., lateral_mm=0., lacet=0., roulis=0.):
        c, s = np.cos(np.radians(pitch)), np.sin(np.radians(pitch))
        rotation = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        if roulis:
            cr, sr = np.cos(np.radians(roulis)), np.sin(np.radians(roulis))
            rotation = rotation @ np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
        if lacet:
            cz, sz = np.cos(np.radians(lacet)), np.sin(np.radians(lacet))
            rotation = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ rotation
        return self.angles_plateau(rotation, np.array([0., lateral_mm, hauteur_mm]) / 1000)

    def angles_plateau(self, rotation, translation):
        """Rotation et translation (m) autour du centre neutre du plateau."""
        v = self.origine + translation + self.points @ rotation.T - self.centres
        a = 2 * np.sum(v * self.bras, axis=1)
        b = 2 * np.sum(v * self.tangentes, axis=1)
        cosine = (np.sum(v*v + self.bras*self.bras, axis=1) - .105**2) / np.hypot(a, b)
        if np.any(np.abs(cosine) > 1):
            raise ValueError("Pose hors de portée des biellettes")
        phi, delta = np.arctan2(b, a), np.arccos(cosine)
        solutions = np.stack((phi + delta, phi - delta))
        solutions = (solutions + np.pi) % (2*np.pi) - np.pi
        q = solutions[np.argmin(abs(solutions), axis=0), np.arange(6)]
        if np.any((q < self.bounds[:, 0]) | (q > self.bounds[:, 1])):
            raise ValueError("La pose dépasse une butée de servo")
        return q

    def fermer_coque(self, u, correction=None):
        # Terminer l'orientation au-dessus du bord. Le dernier tronçon
        # descend verticalement, et se parcourt en sens inverse au réveil.
        entree=.68
        approche=min(1.,u/entree)
        plongee=max(0.,(u-entree)/(1.-entree))
        dx,dy,dp = correction if correction is not None else (0.,0.,0.)
        pitch = np.radians((self.tangage_repos-2)*approche + dp)
        c, s = np.cos(pitch), np.sin(pitch)
        rotation = np.array([[c,0,s],[0,1,0],[-s,0,c]])
        translation = approche*(self.repos-self.origine+[.0025,0,.010])
        translation[2] -= .0115*plongee
        translation[:2] += [dx,dy]
        return self.angles_plateau(rotation, translation)

    def pose(self, d):
        r = d.site_xmat[self.head].reshape(3, 3) @ self.rotation.T
        return np.degrees(np.array([np.arctan2(r[2, 1], r[2, 2]),
                                    np.arcsin(np.clip(-r[2, 0], -1, 1)),
                                    np.arctan2(r[1, 0], r[0, 0])]))


def camera(cam):
    cam.lookat[:] = [0, 0, .172]
    cam.distance, cam.azimuth, cam.elevation = .66, 140, -8


def jouer(args):
    model = mj.MjModel.from_xml_path(str(HERE / "reachy_105.xml"))
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    robot = Plateforme(model, data)
    lengths = np.linalg.norm(data.site_xpos[robot.haut] - data.site_xpos[robot.bas], axis=1)
    if not np.allclose(lengths, .105, atol=1e-8, rtol=0):
        raise RuntimeError(f"Longueur de biellette incorrecte : {lengths}")
    print(f"Centre de la tête au neutre géométrique : {1000 * robot.origine[2]:.2f} mm (repère Pollen)")
    frames, holds = [], []
    max_gap = max_side = max_force = max_drift = 0.0
    dt = model.opt.timestep
    with ExitStack() as stack:
        viewer = renderer = None
        if args.voir:
            from mujoco import viewer as ui
            viewer = stack.enter_context(ui.launch_passive(model, data))
            camera(viewer.cam)
        if args.gif:
            from PIL import Image
            renderer = stack.enter_context(mj.Renderer(model, height=400, width=420))
            cam = mj.MjvCamera()
            camera(cam)
        debut = time.monotonic()
        for step in range(round(PLATEAUX[-1][0] / dt)):
            if step % round(.02 / dt) == 0:  # Consignes servo à 50 Hz
                data.ctrl[robot.ctrl] = robot.angles(consigne(step * dt))
            mj.mj_step(model, data)
            mj.mj_forward(model, data)
            roll, pitch, yaw = robot.pose(data)
            gap = np.linalg.norm(data.site_xpos[robot.haut] - robot.attaches(data), axis=1)
            max_gap = max(max_gap, 1000 * max(gap))
            max_side = max(max_side, abs(roll), abs(yaw))
            max_drift = max(max_drift, 1000 * np.linalg.norm(data.site_xpos[robot.head] - robot.origine))
            max_force = max(max_force, max(abs(data.actuator_force[robot.ctrl])))
            if step + 1 in [round(t / dt) for t in (.8, 1.75, 2.75, 3.7, 5.)]:
                holds.append(pitch)
            if renderer and step % round(.05 / dt) == 0:
                renderer.update_scene(data, camera=cam)
                frames.append(Image.fromarray(renderer.render().copy()))
            if viewer and step % round(.016 / dt) == 0:
                if not viewer.is_running():
                    return
                viewer.sync()
                time.sleep(max(0, debut + data.time - time.monotonic()))
        if frames:
            frames[0].save(args.gif, save_all=True, append_images=frames[1:], duration=50, loop=0)
    print("Tangage aux cinq paliers (degrés) :", " / ".join(f"{p:.2f}" for p in holds))
    print(f"Écart maximal des rotules : {max_gap:.4f} mm. Roulis/lacet max. : {max_side:.2f}°.")
    print(f"Déplacement max. du centre : {max_drift:.2f} mm. Couple max. des six servos : {max_force:.3f} N.m.")
    if (np.max(np.abs(np.array(holds) - [0, 10, 0, 10, 0])) > 1.2 or
            max_gap > .05 or max_side > 1 or max_drift > 3 or max_force >= .184 or
            np.any(data.warning.number) or not np.isfinite(data.qpos).all()):
        raise RuntimeError("Le geste sort des tolérances de simulation.")
    print("Neutre, deux hochements et retour vérifiés.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--voir", action="store_true", help="ouvrir le visualiseur pendant le geste")
    parser.add_argument("--gif", type=Path, help="enregistrer le geste")
    jouer(parser.parse_args())
