"""Lecture des trajectoires mesurées du prototype, avec caméra orbitale libre."""
import time

import mujoco as mj
import numpy as np

from gestes import HERE
from emotions import CATALOGUE
from passages_cables import Cablage

GESTE_OUI = dict(command='OUI', label='Oui', direction='oui+', amplitude=.92, duration=1.6, cycles=1)


def modele_atelier(scene):
    spec = mj.MjSpec.from_file(str(scene))
    spec.add_mesh(name="apercu_chapes_k", file=str((scene.parent/"pieces/diy/apercu-chapes-k.stl").resolve()),
                  scale=[.001]*3)
    for rod in [g for g in spec.geoms if g.meshname == "stewart_link_rod"]:
        # Le gabarit K de 15 mm et la tige M3 partagent les centres à ±42,5 mm.
        rot = np.empty(9)
        mj.mju_quat2Mat(rot, rod.quat)
        dx = rot.reshape(3,3)[:,0] * .033
        local = dict(group=5, mass=0., contype=0, conaffinity=0)
        rod.parent.add_geom(name="chapes_k_"+rod.parent.name, type=mj.mjtGeom.mjGEOM_MESH,
                            meshname="apercu_chapes_k", pos=rod.pos, quat=rod.quat,
                            rgba=[.21,.23,.26,1], **local)
        rod.parent.add_geom(name="tige_m3_"+rod.parent.name, type=mj.mjtGeom.mjGEOM_CYLINDER,
                            fromto=np.r_[rod.pos-dx,rod.pos+dx], size=[.0015,0,0],
                            rgba=[.65,.67,.70,1], **local)
    coque = spec.mesh("head_back_3dprint")
    # Avec des UV, le moteur OpenGL respecte les normales fournies plutôt que
    # de remplacer certains sommets par la normale plate du triangle.
    with (scene.parent / coque.file).open("rb") as stl:
        stl.seek(80)
        triangles = int.from_bytes(stl.read(4), "little")
    coque.usertexcoord = [0., 0.]
    coque.userfacetexcoord = np.zeros(3 * triangles, dtype=np.int32)
    modele = spec.compile()
    modele.light_specular[:] = .04
    modele.light_diffuse[:] = .40
    modele.vis.headlight.diffuse[:] = .48
    # La vue d'inspection reste lisible de près sans l'ombre crénelée des tiges.
    modele.light_castshadow[:] = False
    return modele


def lisser_autour_des_moyeux(modele, donnees):
    coque = modele.mesh("head_back_3dprint")
    (geom,) = np.flatnonzero((modele.geom_type == mj.mjtGeom.mjGEOM_MESH) &
                             (modele.geom_dataid == coque.id))
    axes = donnees.geom_xmat[geom].reshape(3, 3)
    depart = int(coque.vertadr[0])
    sommets = modele.mesh_vert[depart:depart + coque.vertnum[0]] @ axes.T + donnees.geom_xpos[geom]
    debut = modele.mesh_normaladr[coque.id]
    normales = modele.mesh_normal[debut:debut + len(sommets)]
    for cote in ("left_antenna", "right_antenna"):
        corps = modele.joint(cote).bodyid[0]
        pivot = donnees.xmat[corps].reshape(3, 3)
        locaux = (sommets - donnees.xpos[corps]) @ pivot
        distance = np.linalg.norm(locaux, axis=1)
        # Prolonger la courbure extérieure jusqu'au bord du perçage en
        # échantillonnant le flanc voisin dans un rayon de 16 à 32 mm.
        voisins = (distance > .016) & (distance < .032) & (normales @ (-pivot[:, 2] @ axes) > .45)
        points, directions = sommets[voisins], normales[voisins]
        if not len(points):
            continue
        pourtour = (distance < .020) & (np.linalg.norm(locaux[:, :2], axis=1) > .008)
        for i in np.flatnonzero(pourtour):
            ecarts = (points - sommets[i]) / .009
            cible = np.exp(-np.sum(ecarts**2, axis=1)) @ directions
            cible /= max(np.linalg.norm(cible), 1e-12)
            poids = np.clip((.020 - distance[i]) / .005, 0., 1.)
            normale = normales[i] * (1 - poids) + cible * poids
            normales[i] = normale / max(np.linalg.norm(normale), 1e-12)


class ApercuPollen:
    def __init__(self, durees_cycle=(5.,5.)):
        self.durees_cycle = durees_cycle
        self.modele = modele_atelier(HERE.parent/'pollen-diy'/'scene-fixations-options.xml')
        self.donnees = mj.MjData(self.modele)
        mj.mj_kinematics(self.modele, self.donnees)
        lisser_autour_des_moyeux(self.modele, self.donnees)
        self.cablage = Cablage(self.modele, self.donnees)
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
        self.expressions['OUI'] = GESTE_OUI
        with np.load(HERE/'atelier/emotions/mouvements-pollen.npz', allow_pickle=False) as archive:
            self.gestes = dict(archive)
        self.expression = None
        self.temps_expression = 0.
        self.cable = self.faisceaux['descente'][-1]
        self.etat = 'endormi'
        self.trace = None
        self.appliquer(self.descente[-1])

    def choisir_rotules(self, choix):
        if choix not in ("POLLEN","ALIEXPRESS"):
            raise ValueError("Version de rotule inconnue")
        for g in range(self.modele.ngeom):
            if self.modele.geom(g).name.startswith(("chapes_k_","tige_m3_")):
                self.modele.geom_group[g] = 2 if choix=="ALIEXPRESS" else 5
            elif (self.modele.geom_type[g]==mj.mjtGeom.mjGEOM_MESH and
                  self.modele.geom_dataid[g]==self.modele.mesh("stewart_link_rod").id):
                self.modele.geom_group[g] = 2 if choix=="POLLEN" else 5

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
