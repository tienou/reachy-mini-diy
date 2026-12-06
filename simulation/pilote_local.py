"""Cycle local et visée du prototype MG90S. Aucun transport réseau dans la boucle."""
from collections import deque
import math
import time

import mujoco as mj
import numpy as np


class PiloteLocal:
    def __init__(self, robot, moteurs=None):
        self.robot, self.moteurs = robot, moteurs
        self.intention = "DODO"
        self.azimut = self.site = self.lacet = self.inclinaison = 0.
        self.derniere_voix = self.dernier_visage = -math.inf
        self.azimut_son = None
        self.historique = deque(maxlen=150)
        self.voix_en_veille = self.direction_reveil = None
        self.dernier_tick = None
        self.expression_attendue = None
        self.alimente = False
        self.neutre = robot.levee[-1]
        m = robot.modele
        self.axes = m.jnt_qposadr[m.actuator_trnid[:,0]]
        self.axe_lacet = m.joint("yaw_body").qposadr.item()
        calcul = mj.MjData(m)
        def rotation(q):
            calcul.qpos[:] = q
            mj.mj_kinematics(m,calcul)
            return calcul.body("xl_330").xmat.reshape(3,3).copy()
        self.reference = rotation(self.neutre)
        self.tangages = [(0.,self.neutre,robot.faisceaux["levee"][-1])]
        for nom in ("oui+", "oui-"):
            for q,c in zip(robot.gestes[nom],robot.gestes["cable_"+nom]):
                avant = (rotation(q) @ self.reference.T)[:,0]
                self.tangages.append((math.degrees(math.asin(np.clip(avant[2],-1,1))),q,c))
        self.tangages.sort(key=lambda t:t[0])

    def rotation_actuelle(self):
        return self.robot.donnees.body("xl_330").xmat.reshape(3,3) @ self.reference.T

    def _rotation_au(self, instant, maintenant):
        if (self.robot.etat != "éveillé" or self.intention != "REVEIL" or
                not self.historique or not 0 <= maintenant-instant <= .6 or
                instant < self.historique[0][0]):
            return None
        return next(r for t,r in reversed(self.historique) if t <= instant)

    def vers_voix(self, azimut_relatif, instant, maintenant):
        """Angle calibré en degrés, positif à gauche, zéro devant les micros."""
        if not math.isfinite(azimut_relatif) or not 0 <= maintenant-instant <= .6:
            return
        a = math.radians(azimut_relatif)
        if self.robot.etat == "endormi":
            v = self.rotation_actuelle() @ [math.cos(a),math.sin(a),0]
            self.voix_en_veille = (instant,math.degrees(math.atan2(v[1],v[0])))
            return
        r = self._rotation_au(instant,maintenant)
        if r is None:
            return
        self.derniere_voix = instant
        v = r @ [math.cos(a),math.sin(a),0]
        self.azimut_son = math.degrees(math.atan2(v[1],v[0]))
        ecart = abs((self.azimut_son-self.azimut+180)%360-180)
        if instant-self.dernier_visage >= .45 or ecart > 15.:
            self.azimut = self.azimut_son

    def vers_visage(self, x, y, instant, maintenant, *, camera_seule=False, optique=(1.,1.,0.,0.)):
        """Coordonnées normalisées depuis l'œil, droite et bas positifs."""
        r = self._rotation_au(instant,maintenant)
        if r is None or not all(math.isfinite(v) and abs(v)<=1 for v in (x,y)):
            return
        if not camera_seule and not 0 <= instant-self.derniere_voix < 2:
            return
        fx,fy,cx,cy=optique
        v = r @ [1.,-(x-cx)/fx,-(y-cy)/fy]
        angle = math.degrees(math.atan2(v[1],v[0]))
        if not camera_seule and (self.azimut_son is None or abs((angle-self.azimut_son+180)%360-180)>30):
            return
        self.azimut = angle
        self.site = math.degrees(math.atan2(v[2],math.hypot(*v[:2])))
        self.dernier_visage = instant

    def avancer(self, demande=None, maintenant=None):
        t = time.monotonic() if maintenant is None else maintenant
        dt = min(.08, max(0.,t-self.dernier_tick)) if self.dernier_tick is not None else 0.
        self.dernier_tick = t
        robot = self.robot
        if demande in ("REVEIL","DODO"):
            self.intention = demande
            if demande == "DODO":
                self.expression_attendue = self.direction_reveil = self.voix_en_veille = None
        elif demande in robot.expressions and robot.etat == "éveillé":
            self.expression_attendue = demande
        action = None
        if robot.etat == "endormi" and self.intention == "REVEIL":
            if self.voix_en_veille and 0 <= t-self.voix_en_veille[0] <= 1.8:
                self.direction_reveil = self.voix_en_veille[1]
            self.voix_en_veille = None
            if self.moteurs:
                self.moteurs.preparer()
                self.moteurs.ecrire(robot.levee[0,self.axes])
                # La réénumération USB précède le début de la trajectoire.
                if maintenant is None: t = time.monotonic()
                self.dernier_tick = t
            self.alimente = True
            action = "REVEIL"
        elif robot.etat == "éveillé":
            expr = self.expression_attendue
            recent = t-max(self.derniere_voix,self.dernier_visage)<2.
            centrer = self.intention=="DODO" or expr or not recent
            cible = 0. if centrer else np.clip(self.azimut,-9.,9.)
            site = 0. if centrer else np.clip(self.site,-8.,8.)
            self.lacet += float(np.clip(cible-self.lacet,-18*dt,18*dt))
            self.inclinaison += float(np.clip(site-self.inclinaison,-15*dt,15*dt))
            if abs(self.lacet)+abs(self.inclinaison)<.001:
                robot.appliquer(self.neutre)
                robot.cable=robot.faisceaux["levee"][-1]
                if self.intention=="DODO": action="DODO"
                elif expr:
                    action=expr
                    self.expression_attendue=None
            else:
                _,q,c = min(self.tangages,key=lambda row:abs(row[0]-self.inclinaison))
                pose=q.copy()
                pose[self.axe_lacet]+=math.radians(self.lacet)
                robot.appliquer(pose)
                rotation=math.radians(self.lacet)
                rz=np.array([[math.cos(rotation),-math.sin(rotation),0],
                             [math.sin(rotation),math.cos(rotation),0],[0,0,1]])
                pivot=robot.donnees.joint("yaw_body").xanchor
                robot.cable=(c-pivot)@rz.T+pivot
        robot.avancer(action,t)
        if self.alimente and self.moteurs:
            self.moteurs.ecrire(robot.donnees.qpos[self.axes])
        if robot.etat=="endormi" and self.alimente:
            if self.moteurs: self.moteurs.repos()
            self.alimente=False
        if robot.etat=="éveillé" and self.intention=="REVEIL":
            self.historique.append((t,self.rotation_actuelle().copy()))
            if self.direction_reveil is not None:
                self.azimut=self.azimut_son=self.direction_reveil
                self.derniere_voix=t
                self.direction_reveil=None
        else:
            self.historique.clear()
            self.derniere_voix=self.dernier_visage=-math.inf
            self.site=self.azimut=0.
            self.azimut_son=None
