"""Commander le hochement, le sommeil et le réveil de Reachy au micro Windows."""
import math
import os
import sys
import queue
import subprocess
import threading
import time
from contextlib import contextmanager

import mujoco as mj
import mujoco.viewer as ui
import numpy as np

from gestes import HERE, Plateforme, camera, consigne
from appui_dodo import BOSSAGES, DESCENTE, TANGAGE
from repli_antennes import SUPPORTS
from emotions import EMOTIONS, charger


HOCHEMENT = [(.24,-7), (.63,22), (.96,-6), (1.30,17), (1.67,0)]
DUREE_TRANSITION = 2.6
DUREE_CENTRAGE = .8
# Le second axe est la progression du repli (de 0 à 1).
POSE_DODO = (TANGAGE, 1.)


def repli_antennes(progression, neutre=(0.,0.), limites=None):
    # La gauche passe en premier. Au réveil, la droite libère le passage.
    # Approche en retrait de 0,2° du contact mécanique, puis dépose sans couple.
    droite,gauche=limites if limites is not None else (SUPPORTS['right'].butee,SUPPORTS['left'].butee)
    butee_g = gauche - .2
    butee_d = droite + .2
    if any(neutre):
        cible = np.array([butee_d, butee_g])
        parts = np.clip((progression-np.array([0., .55]))/.45, 0., 1.)
        return np.radians(neutre + parts*(cible-neutre))
    gauche = neutre[1]+consigne(progression, [(.30, 0.), (.85, butee_g-neutre[1]), (1., butee_g-neutre[1])])
    droite = neutre[0]+consigne(progression, [(.62, 0.), (1., butee_d-neutre[0])])
    return np.radians([droite, gauche])


@contextmanager
def microphone(language="fr"):
    if getattr(sys, "frozen", False):
        cmd = [sys.executable, "--listen", language]
    elif language == "fr" and sys.platform == "win32" and not os.getenv("REACHY_MODELS") and not os.getenv("REACHY_MODELE_VOSK"):
        cmd = ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
               "-File", str(HERE / "ecouter-oui.ps1")]
    else:
        cmd = [sys.executable, "-u", str(HERE / "ecouter_vosk.py"), language]
    commandes = queue.SimpleQueue()
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding="utf-8", errors="replace",
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as proc:
        try:
            first = proc.stdout.readline().strip()
            if first != "PRET":
                raise RuntimeError(f"Micro indisponible. {first} {proc.stdout.read().strip()}")
            print("Micro prêt. Dis « oui », « dodo » ou « réveille-toi ».", flush=True)

            def ecouter():
                for ligne in proc.stdout:
                    if ligne.strip() in ("OUI", "DODO", "REVEIL"):
                        commandes.put(ligne.strip())
                    else:
                        print(ligne.strip(), flush=True)

            lecteur = threading.Thread(target=ecouter, daemon=True)
            lecteur.start()
            yield commandes, proc
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait()


class MouvementVocal:
    def __init__(self, model, data):
        self.modele = model
        self.robot = Plateforme(model, data)
        self.antennes = [model.actuator(cote + "_antenna").id for cote in ("right", "left")]
        self.corps = model.actuator("yaw_body").id
        self.clips = {}
        self.etat = "éveillé"
        self.debut = 0.
        self.pose_depart = (0., 0.)
        self.portees = {}
        self.secteurs = {}
        for g in range(model.ngeom):
            nom = model.geom(g).name or ""
            if nom.startswith("chant_"):
                self.portees[g] = model.geom("peau_portante").id
                self.secteurs[g] = int(nom[6:]) // 90
        if not self.portees:
            for i in range(len(BOSSAGES)):
                g = model.geom(f'assise_{i}').id
                self.portees[g] = model.geom(f'bossage_{i}').id
                self.secteurs[g] = i
        self.contact_depuis = None
        self.reprise = None
        self.axe_reveil = None
        self.centrage = None
        self.neutre = np.zeros(model.nu)
        self.neutre[self.robot.ctrl] = self.robot.angles(0.)
        if self.robot.fermeture:
            mj.mj_resetDataKeyframe(model, data, model.key("eveil").id)
            mj.mj_forward(model, data)
            self.neutre[self.antennes]=data.ctrl[self.antennes]
        self.limites_antennes=np.degrees([model.joint("right_antenna").range[0],
                                          model.joint("left_antenna").range[1]])
        self.antenne_deg=np.degrees(self.neutre[self.antennes])
        self.regard = np.zeros(2)  # Tangage et lacet du suivi visuel, en degrés.

    def charges_appuis(self, data):
        charges = [0.]*4
        effort = np.zeros(6)
        for i, contact in enumerate(data.contact):
            for a, b in ((contact.geom1, contact.geom2), (contact.geom2, contact.geom1)):
                if self.portees.get(a) == b:
                    mj.mj_contactForce(self.modele, data, i, effort)
                    charges[self.secteurs[a]] += max(0., float(effort[0]))
        return charges

    def contacts_porteurs(self, data):
        return sum(charge > .02 for charge in self.charges_appuis(data))

    def pose(self, temps):
        t = max(0., temps - self.debut)
        if self.etat == "hochement":
            if t < HOCHEMENT[-1][0]:
                return consigne(t, HOCHEMENT), 0.
            self.etat = "éveillé"
        if self.etat in ("endormissement", "réveil"):
            dormir = self.etat == "endormissement"
            cible = POSE_DODO if dormir else (0., 0.)
            if t < DUREE_TRANSITION:
                u = consigne(t, [(DUREE_TRANSITION, 1.)])
                return tuple(a + (b-a)*u for a, b in zip(self.pose_depart, cible))
            self.etat = "pose sur appui" if dormir else "éveillé"
        return POSE_DODO if self.etat in ("endormi", "pose sur appui") else (0., 0.)

    def appliquer(self, data, commande=None, visage=None):
        if commande in EMOTIONS and self.etat == "éveillé":
            if commande not in self.clips:
                self.clips[commande] = charger(commande, self.robot, self.corps, self.antennes, self.modele.nu)
                if self.robot.fermeture:
                    _, positions = self.clips[commande]
                    offsets = positions[:, self.antennes]
                    centre = self.neutre[self.antennes]
                    limites = self.modele.actuator_ctrlrange[self.antennes]
                    marge = np.where(offsets > 0, limites[:,1]-centre, centre-limites[:,0])
                    angles = centre + offsets*np.minimum(1., marge/np.radians(82))
                    # Réserver les angles convergents au geste de croisement,
                    # qui commande une avance contrôlée entre les antennes.
                    angles[:,0]=np.maximum(angles[:,0],np.radians(40.))
                    angles[:,1]=np.minimum(angles[:,1],np.radians(-40.))
                    if commande == 'TIMIDITE':
                        # Prendre de l'avance à gauche avant que les tiges ne
                        # se croisent de face, puis revenir par le même chemin.
                        temps=self.clips[commande][0]
                        phase=np.interp(temps/temps[-1],[0.,.36,.63,1.],[0.,1.,1.,0.])
                        phase=phase*phase*(3.-2.*phase)
                        angles=np.radians(np.column_stack([
                            np.interp(phase,[0.,.2,1.],[self.antenne_deg[0],60.,20.]),
                            np.interp(phase,[0.,.2,1.],[self.antenne_deg[1],-48.,-10.])]))
                    positions[:, self.antennes] = angles
            self.etat, self.debut = commande, data.time
            self.depart_expression = data.ctrl.copy()
        if self.etat in EMOTIONS:
            temps, positions = self.clips[self.etat]
            t = data.time - self.debut
            if commande == "DODO" or t >= temps[-1]:
                self.etat = "éveillé"
            else:
                i = max(0, temps.searchsorted(t, side="right")-1)
                u = (t-temps[i]) / (temps[i+1]-temps[i])
                cible = positions[i] + u*(positions[i+1]-positions[i])
                gain = min(t/.32, 1.)
                gain = gain*gain*(3-2*gain)
                data.ctrl[:] = self.depart_expression + gain*(cible-self.depart_expression)
                return
        tangage, progression_dodo = self.pose(data.time)
        progression_dodo = min(1., max(0., progression_dodo))
        if commande == "OUI" and self.etat == "éveillé":
            self.etat, self.debut = "hochement", data.time
        elif ((commande == "DODO" and self.etat in ("hochement", "éveillé", "réveil")) or
              (commande == "REVEIL" and self.etat in ("endormissement", "pose sur appui", "endormi"))):
            recentrer = commande == "DODO" and self.etat != "réveil"
            if self.etat == "endormi":
                self.reprise = (data.time, data.actuator_length.copy())
                if self.robot.fermeture:
                    self.axe_reveil = self.mesure_axe(data), np.zeros(3)
                self.modele.opt.disableactuator &= ~1
            elif self.centrage is not None or recentrer:
                self.reprise = (data.time, data.ctrl.copy())
            self.centrage = None
            self.etat = "endormissement" if commande == "DODO" else "réveil"
            if commande == "DODO":
                self.axe_reveil = None
            self.debut, self.pose_depart = data.time, (tangage, progression_dodo)
            self.contact_depuis = None
            if recentrer:
                self.regard[:] = 0.
                if max(abs(data.ctrl-self.neutre)) > math.radians(10):
                    self.centrage = data.ctrl.copy()
                    self.debut += DUREE_CENTRAGE
                    self.pose_depart = (0., 0.)
                    self.reprise = None
        if self.centrage is not None:
            if data.time < self.debut:
                t = max(0., data.time - (self.debut-DUREE_CENTRAGE))
                gain = consigne(t, [(DUREE_CENTRAGE, 1.)])
                data.ctrl[:] = self.centrage + gain*(self.neutre-self.centrage)
                return
            self.centrage = None
        if self.etat == "pose sur appui":
            if self.contacts_porteurs(data) != 4:
                self.contact_depuis = None
            elif self.contact_depuis is None:
                self.contact_depuis = data.time
            elif data.time - self.contact_depuis >= .15:
                self.modele.opt.disableactuator |= 1  # Les neuf MG90S appartiennent au groupe 0.
                self.etat = "endormi"
        cible = np.zeros(2)
        if self.etat == "éveillé" and visage is not None:
            x, y = visage  # Image brute : droite caméra = droite du robot.
            axes = np.array([y, -x])
            cible = np.sign(axes) * np.maximum(abs(axes)-.07, 0) / .93 * [8., 13.]
        self.regard += np.clip(.17 * (cible-self.regard), -.4, .4)
        self.regard[abs(self.regard) < .015] = 0.
        pitch, yaw = self.regard
        levee = max(abs(pitch)/8., abs(yaw)/13.) * 2.5
        data.ctrl[self.corps] = math.radians(.8*yaw)
        # Approcher les appuis avant le passage des antennes au-dessus du toit.
        appui = consigne(progression_dodo, [(.52, 1.), (1., 1.)])
        tangage += TANGAGE * (appui - progression_dodo)
        if self.robot.fermeture and self.etat in ("endormissement", "pose sur appui", "endormi", "réveil"):
            correction = None
            if self.etat == "réveil" and self.axe_reveil is not None:
                # Pendant le dégagement, suivre la position effectivement prise sur
                # les quatre appuis, y compris après un long repos sous son poids.
                axe, integrale = self.axe_reveil
                if progression_dodo >= .68:
                    erreur = axe - self.mesure_axe(data)
                    integrale += .12*erreur
                    integrale[:] = np.clip(integrale, [-.004,-.004,-2.], [.004,.004,2.])
                    correction = integrale + .6*erreur
                else:
                    correction = integrale*np.clip((progression_dodo-.38)/.3,0.,1.)
            data.ctrl[self.robot.ctrl] = self.robot.fermer_coque(progression_dodo, correction)
        else:
            data.ctrl[self.robot.ctrl] = self.robot.angles(tangage + pitch, levee-(DESCENTE + 1.) * appui,
                                                           -1.3 * appui, lacet=yaw)
        data.ctrl[self.antennes] = repli_antennes(progression_dodo,self.antenne_deg,self.limites_antennes)
        if self.etat == "hochement":
            accent = math.radians(.75*tangage)
            data.ctrl[self.antennes] = self.neutre[self.antennes]+(accent,-accent)
        if self.reprise is not None:
            debut, angles = self.reprise
            t = data.time - debut
            if t < .5:
                gain = consigne(t, [(.5, 1.)])
                data.ctrl[:] = angles + gain * (data.ctrl - angles)
            else:
                self.reprise = None

    def mesure_axe(self, data):
        x,y = data.site_xpos[self.robot.head,:2]
        return np.array([x,y,self.robot.pose(data)[1]])

    def avancer(self, model, data, commande=None, visage=None):
        self.appliquer(data, commande, visage)
        mj.mj_step(model, data, nstep=round(.02 / model.opt.timestep))


def main():
    m = mj.MjModel.from_xml_path(str(HERE / "reachy_105.xml"))
    d = mj.MjData(m)
    mj.mj_forward(m, d)
    mouvement = MouvementVocal(m, d)
    with microphone() as (commandes, proc), ui.launch_passive(m, d) as vue:
        camera(vue.cam)
        deadline = time.monotonic()
        while vue.is_running():
            if proc.poll() is not None:
                raise RuntimeError("L'écoute du micro s'est arrêtée. Vérifie le micro par défaut dans Windows.")
            try:
                commande = commandes.get_nowait()
            except queue.Empty:
                commande = None
            mouvement.avancer(m, d, commande)
            statut = {"éveillé": "Micro actif - dis oui ou dodo", "hochement": "Oui entendu",
                      "endormissement": "Bonne nuit...", "pose sur appui": "Recherche des appuis",
                      "endormi": "Dodo - dis reveille-toi",
                      "réveil": "Bonjour !"}[mouvement.etat]
            vue.set_texts((None, mj.mjtGridPos.mjGRID_TOPLEFT, "Reachy", statut))
            vue.sync()
            deadline = max(deadline + .02, time.monotonic())
            time.sleep(max(0, deadline - time.monotonic()))


if __name__ == "__main__":
    main()
