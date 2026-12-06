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
        for trace in (self.descente, self.levee):
            if trace.ndim != 2 or trace.shape[1] != self.modele.nq or len(trace) < 2:
                raise ValueError('Trajectoire Pollen incompatible avec la scène.')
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
            self.appliquer(self.trace[round(u*(len(self.trace)-1))])
            if u >= 1.:
                self.etat = 'endormi' if self.trace is self.descente else 'éveillé'
                self.trace = None
