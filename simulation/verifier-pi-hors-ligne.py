"""Rejouer les WAV dans le pilote local, y compris sans aucun nouveau socket."""
import argparse
from pathlib import Path
import math
import socket
import wave
from unittest.mock import patch

import numpy as np
from apercu_pollen import ApercuPollen
from compagnon_pi import ReconnaissanceLocale
from pilote_local import PiloteLocal
from speech_languages import model_path


class SortiesMesurees:
    def __init__(self):
        self.puissance=False
        self.coupures=0
        self.consigne=None

    def preparer(self):
        assert not self.puissance
        self.puissance=True

    def ecrire(self, q):
        assert self.puissance and len(q)==9
        self.consigne=q.copy()

    def repos(self):
        assert self.puissance
        self.coupures+=1
        self.puissance=False


def verifier(dossier, dodo, reveil):
    import vosk
    vosk.SetLogLevel(-1)
    reco=ReconnaissanceLocale(dossier,"fr",16000)
    def entendre(path):
        with wave.open(str(path)) as fichier:
            assert fichier.getframerate()==16000 and fichier.getnchannels()==1 and fichier.getsampwidth()==2
            pcm=fichier.readframes(fichier.getnframes())+bytes(48000)
        commandes=[cmd for i in range(0,len(pcm),1600) if (cmd:=reco.bloc(pcm[i:i+1600]))]
        assert len(commandes)==1,(path,commandes)
        return commandes[0]
    robot=ApercuPollen(durees_cycle=(8.3,29.4))
    sorties=SortiesMesurees()
    pilote=PiloteLocal(robot,sorties)
    t=0.
    def tick(cmd=None):
        nonlocal t
        t+=.02
        pilote.avancer(cmd,t)
    def attendre(etat):
        for _ in range(1600):
            if robot.etat==etat:return
            tick()
        raise AssertionError(robot.etat)
    cmd=entendre(reveil)
    assert cmd=="REVEIL"
    tick(cmd)
    attendre("éveillé")
    cmd=entendre(dodo)
    assert cmd=="DODO"
    tick(cmd)
    for _ in range(150): tick()
    assert robot.etat=="endormissement" and sorties.puissance
    pose=robot.donnees.qpos.copy()
    # L'observateur reçoit réellement la dernière pose puis perd sa liaison.
    emetteur,observateur=socket.socketpair()
    with emetteur,observateur:
        emetteur.sendall(robot.etat.encode())
        assert observateur.recv(128).decode()=="endormissement"
        observateur.shutdown(socket.SHUT_RDWR)
        assert emetteur.recv(1)==b""
    with patch("socket.socket",side_effect=AssertionError("Accès réseau pendant la coupure")), \
         patch("socket.getaddrinfo",side_effect=AssertionError("DNS pendant la coupure")):
        attendre("endormi")
        assert np.allclose(sorties.consigne,robot.descente[-1,pilote.axes]) and not np.allclose(pose,robot.descente[-1])
        assert sorties.coupures==1 and not sorties.puissance
        pilote.vers_voix(8,t,t)
        pilote.vers_visage(.4,.1,t,t)
        tick(entendre(dodo));tick()
        assert sorties.coupures==1 and not sorties.puissance
        # Le mot de réveil lui-même fournit la première direction exploitable.
        pilote.vers_voix(4,t,t)
        direction_attendue=pilote.voix_en_veille[1]
        tick(entendre(reveil));attendre("éveillé")
        assert sorties.puissance and np.allclose(robot.donnees.qpos,robot.levee[-1])
        assert pilote.azimut==direction_attendue and pilote.derniere_voix==t
        # Une personne immobile est à 6° à gauche. Après rotation, l'angle
        # relatif au micro décroît alors que la direction dans la pièce reste fixe.
        pilote.vers_voix(6,t,t)
        for _ in range(25): tick()
        r=pilote.rotation_actuelle()
        yaw=math.degrees(math.atan2(r[1,0],r[0,0]))
        assert 5.5<yaw<6.5,yaw
        pilote.vers_voix(6-yaw,t,t)
        assert abs(pilote.azimut-6)<.15
        # Le visage est légèrement à droite et plus haut dans le grand œil.
        pilote.vers_visage(.06,-.07,t,t,optique=(1.2,1.3,0,0))
        for _ in range(20):tick()
        v=pilote.rotation_actuelle()[:,0]
        yaw_final=math.degrees(math.atan2(v[1],v[0]))
        elevation=math.degrees(math.asin(v[2]))
        assert yaw_final<yaw-1 and elevation>1,(yaw_final,elevation)
        tick("DODO");attendre("endormi")
        assert sorties.coupures==2
    print(f"Dodo en cours lors de la coupure. Réveil Vosk hors ligne. Voix {yaw:.1f}°, "
          f"puis visage {yaw_final:.1f}° / {elevation:.1f}°. Deux coupures de la puissance simulée.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--modele",type=Path,default=model_path("fr"))
    p.add_argument("--dodo",type=Path,required=True)
    p.add_argument("--reveil",type=Path,required=True)
    a=p.parse_args()
    verifier(a.modele,a.dodo,a.reveil)
