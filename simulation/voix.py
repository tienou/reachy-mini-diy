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
from emotions import EMOTIONS, charger


HOCHEMENT = [(.24,-7), (.63,22), (.96,-6), (1.30,17), (1.67,0)]
DUREE_TRANSITION = 2.
# Les tiges restent dans l’empreinte du pied sans se croiser.
POSE_DODO = (TANGAGE, -20.)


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
        self.portees = {model.geom(f'assise_{i}').id: model.geom(f'bossage_{i}').id
                        for i in range(len(BOSSAGES))}
        self.contact_depuis = None
        self.reprise = None
        self.regard = np.zeros(2)  # Tangage et lacet du suivi visuel, en degrés.

    def contacts_porteurs(self, data):
        en_charge = set()
        effort = np.zeros(6)
        for i, contact in enumerate(data.contact):
            for a, b in ((contact.geom1, contact.geom2), (contact.geom2, contact.geom1)):
                if self.portees.get(a) == b:
                    mj.mj_contactForce(self.modele, data, i, effort)
                    if effort[0] > .02:
                        en_charge.add(a)
        return len(en_charge)

    def pose(self, temps):
        t = temps - self.debut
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
            self.etat, self.debut = commande, data.time
            self.depart_expression = data.ctrl.copy()
        if self.etat in EMOTIONS:
            temps, positions = self.clips[self.etat]
            t = data.time - self.debut
            if commande == "DODO" or t >= temps[-1]:
                if commande == "DODO":
                    self.reprise = (data.time, data.ctrl.copy())
                self.etat = "éveillé"
            else:
                i = max(0, temps.searchsorted(t, side="right")-1)
                u = (t-temps[i]) / (temps[i+1]-temps[i])
                cible = positions[i] + u*(positions[i+1]-positions[i])
                gain = min(t/.32, 1.)
                gain = gain*gain*(3-2*gain)
                data.ctrl[:] = self.depart_expression + gain*(cible-self.depart_expression)
                return
        tangage, ouverture = self.pose(data.time)
        if commande == "OUI" and self.etat == "éveillé":
            self.etat, self.debut = "hochement", data.time
        elif ((commande == "DODO" and self.etat in ("hochement", "éveillé", "réveil")) or
              (commande == "REVEIL" and self.etat in ("endormissement", "pose sur appui", "endormi"))):
            if self.etat == "endormi":
                self.reprise = (data.time, data.actuator_length.copy())
                self.modele.opt.disableactuator &= ~1
            self.etat = "endormissement" if commande == "DODO" else "réveil"
            self.debut, self.pose_depart = data.time, (tangage, ouverture)
            self.contact_depuis = None
        if self.etat == "pose sur appui":
            if self.contacts_porteurs(data) != len(self.portees):
                self.contact_depuis = None
            elif self.contact_depuis is None:
                self.contact_depuis = data.time
            elif data.time - self.contact_depuis >= .15:
                self.modele.opt.disableactuator |= 1  # Les neuf MG90S appartiennent au groupe 0.
                self.etat = "endormi"
        progression_dodo = ouverture / POSE_DODO[1]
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
        data.ctrl[self.robot.ctrl] = self.robot.angles(tangage + pitch, levee-(DESCENTE + 1.) * progression_dodo,
                                                       -1.3 * progression_dodo, lacet=yaw)
        angle = math.radians(ouverture)
        data.ctrl[self.antennes] = (angle, -angle)
        if self.etat == "hochement":
            accent = math.radians(.75*tangage)
            data.ctrl[self.antennes] = (accent, -accent)
        if self.reprise is not None:
            debut, angles = self.reprise
            t = data.time - debut
            if t < .5:
                gain = consigne(t, [(.5, 1.)])
                data.ctrl[:] = angles + gain * (data.ctrl - angles)
            else:
                self.reprise = None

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
