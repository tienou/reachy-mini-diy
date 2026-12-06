"""Lecture des trajectoires mesurées du prototype, avec caméra orbitale libre."""
import time

import mujoco as mj
import numpy as np

from gestes import HERE
from emotions import CATALOGUE


class ApercuPollen:
    def __init__(self, durees_cycle=(5.,5.)):
        self.durees_cycle = durees_cycle
        self.modele = mj.MjModel.from_xml_path(str(HERE.parent/'pollen-diy'/'scene-fixations-options.xml'))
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
        self.expressions = {row['command']:row for row in CATALOGUE}
        self.expressions['OUI'] = dict(direction='oui+', amplitude=.92, duration=1.6, cycles=1)
        with np.load(HERE/'atelier/emotions/mouvements-pollen.npz', allow_pickle=False) as archive:
            self.gestes = dict(archive)
        self.expression = None
        self.temps_expression = 0.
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
        if self.etat == 'éveillé' and demande in self.expressions:
            self.expression = self.expressions[demande]
            self.etat = 'hochement' if demande == 'OUI' else demande
            self.debut = maintenant
        if self.expression is not None:
            profil = self.expression
            self.temps_expression = maintenant - self.debut
            u = min(1., self.temps_expression / profil['duration'])
            poses = self.gestes[profil['direction']]
            excursion = (1 - np.cos(2*np.pi*u*profil['cycles'])) / 2
            index = round((len(poses)-1)*profil['amplitude']*excursion)
            cible = poses[index]
            courbe = self.gestes['cable_' + profil['direction']][index]
            # Les deux relevés de neutre ont des orientations de rotules légèrement différentes.
            transition = min(1., (len(poses)-1)*excursion/3)
            if transition < 1:
                origine = self.levee[-1].copy()
                vitesse = np.empty(self.modele.nv)
                mj.mj_differentiatePos(self.modele, vitesse, 1., origine, cible)
                mj.mj_integratePos(self.modele, origine, vitesse, transition)
                cible = origine
                courbe = (1-transition)*self.faisceaux['levee'][-1] + transition*courbe
            self.appliquer(cible)
            self.cable = courbe
            if u >= 1:
                self.expression = None
                self.etat = 'éveillé'
            return
        if self.etat == 'endormi' and demande == 'REVEIL':
            self.etat, self.trace, self.debut = 'réveil', self.levee, maintenant
        elif self.etat == 'éveillé' and demande == 'DODO':
            self.etat, self.trace, self.debut = 'endormissement', self.descente, maintenant
        if self.trace is not None:
            # Accélérer la lecture des relevés pour parcourir le cycle dans l'Atelier.
            duree = self.durees_cycle[0 if self.trace is self.descente else 1]
            u = min(1., (maintenant-self.debut)/duree)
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
