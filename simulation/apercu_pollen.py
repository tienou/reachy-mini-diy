"""Lecture des trajectoires mesurées du prototype, avec caméra orbitale libre."""
import time

import mujoco as mj
import numpy as np

from gestes import HERE


class ApercuPollen:
    def __init__(self):
        self.modele = mj.MjModel.from_xml_path(str(HERE.parent/'pollen-diy'/'scene-emboitement-options.xml'))
        self.donnees = mj.MjData(self.modele)
        with np.load(HERE/'cycle_pollen.npz', allow_pickle=False) as archive:
            self.descente = archive['descente']
            self.levee = archive['levee']
            self.faisceaux = {nom: archive['cable_' + nom] for nom in ('descente', 'levee')}
        for nom, trace in [('descente', self.descente), ('levee', self.levee)]:
            if trace.ndim != 2 or trace.shape[1] != self.modele.nq or len(trace) < 2:
                raise ValueError('Trajectoire Pollen incompatible avec la scène.')
            courbes = self.faisceaux[nom]
            if (courbes.ndim != 3 or courbes.shape[0] != len(trace) or courbes.shape[2] != 3
                    or courbes.shape[1] < 2 or not np.isfinite(courbes).all()):
                raise ValueError('Trajectoire du faisceau incompatible avec le mouvement.')
        self.sol = self.modele.geom('floor').id
        self.cable = self.faisceaux['descente'][-1]
        self.etat = 'endormi'
        self.trace = None
        self.appliquer(self.descente[-1])

    def appliquer(self, q):
        self.donnees.qpos[:] = q
        mj.mj_kinematics(self.modele, self.donnees)
        # Éclairage, caméras et géométries utilisent aussi les repères visuels.
        mj.mj_camlight(self.modele, self.donnees)

    def avancer(self, demande, maintenant=None):
        maintenant = time.monotonic() if maintenant is None else maintenant
        if self.etat == 'endormi' and demande == 'REVEIL':
            self.etat, self.trace, self.debut = 'réveil', self.levee, maintenant
        elif self.etat == 'éveillé' and demande == 'DODO':
            self.etat, self.trace, self.debut = 'endormissement', self.descente, maintenant
        if self.trace is not None:
            # Accélérer la lecture des relevés pour parcourir le cycle dans l'Atelier.
            u = min(1., (maintenant-self.debut)/5.)
            index = round(u * (len(self.trace) - 1))
            self.appliquer(self.trace[index])
            self.cable = self.faisceaux['descente' if self.trace is self.descente else 'levee'][index]
            if u >= 1.:
                self.etat = 'endormi' if self.trace is self.descente else 'éveillé'
                self.trace = None

    def afficher_faisceau(self, scene):
        """Vue en transparence du toron Ø9 mm, dans la pose rendue."""
        for geom in scene.geoms[:scene.ngeom]:
            if geom.objtype == mj.mjtObj.mjOBJ_GEOM and geom.objid != self.sol:
                geom.rgba[3] = min(geom.rgba[3], .16)
        for debut, fin in zip(self.cable, self.cable[1:]):
            geom = scene.geoms[scene.ngeom]
            mj.mjv_initGeom(geom, mj.mjtGeom.mjGEOM_CAPSULE, np.zeros(3), debut,
                            np.eye(3).ravel(), np.array([1., .32, .03, 1.], dtype=np.float32))
            mj.mjv_connector(geom, mj.mjtGeom.mjGEOM_CAPSULE, .0045, debut, fin)
            geom.emission = .35
            scene.ngeom += 1
