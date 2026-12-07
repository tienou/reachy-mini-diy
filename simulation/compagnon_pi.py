"""Service autonome du Pi 4. Toutes les entrées sont sur USB ou sur disque."""
import argparse
import json
import logging
import math
from pathlib import Path
import queue
import signal
import threading
import time

from apercu_pollen import ApercuPollen
from pilote_local import PiloteLocal
from speech_languages import COMMANDS, interpret, model_path, normalize


class ReconnaissanceLocale:
    def __init__(self, dossier, langue, frequence):
        import vosk
        self.langue=langue
        self.modele=vosk.Model(str(dossier))
        phrases=[normalize(p) for groupe in COMMANDS[langue] for p in groupe]
        self.rec=vosk.KaldiRecognizer(self.modele,frequence,json.dumps(phrases+["[unk]"],ensure_ascii=False))

    def bloc(self, pcm):
        if self.rec.AcceptWaveform(pcm):
            return interpret(json.loads(self.rec.Result())["text"],self.langue)


def micro(config, publier, stop, eveille):
    import sounddevice as sd
    dev=config["micro"]
    hz=int(sd.query_devices(dev,"input")["default_samplerate"])
    langue=config.get("langue","fr")
    reco=ReconnaissanceLocale(config.get("modele_vosk",model_path(langue)),langue,hz)
    with sd.RawInputStream(device=dev,samplerate=hz,channels=1,dtype="int16") as stream:
        while not stop.is_set():
            pcm,perte=stream.read(hz//10)
            if perte: reco.rec.Reset()
            demande=reco.bloc(bytes(pcm))
            if demande in ("REVEIL","DODO"): publier("parole",demande,time.monotonic())


def direction(config, publier, stop, eveille):
    from xvf_host import find
    c=config["flex"]
    flex=find(vid=int(c.get("vid","0x2886"),0),pid=int(c["pid"],0) if c.get("pid") else None)
    if flex is None: raise OSError("Flex USB absente")
    try:
        while not stop.wait(.1):
            t=time.monotonic()
            valeur=flex.read("DOA_VALUE")
            if valeur and len(valeur)==2 and valeur[1] and 0<=valeur[0]<360:
                publier("direction",c["sens"]*(valeur[0]-c["zero_deg"]),t)
    finally:
        flex.close()


def camera(config, publier, stop, eveille):
    import cv2
    c=config["camera"]
    cascade=c.get("cascade") or str(Path(cv2.data.haarcascades)/"haarcascade_frontalface_default.xml")
    visages=cv2.CascadeClassifier(cascade)
    if visages.empty(): raise OSError("Détecteur local de visage absent")
    cap=cv2.VideoCapture(c["peripherique"],cv2.CAP_V4L2)
    try:
        if not cap.isOpened(): raise OSError("OV4689 absente")
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
        cap.set(cv2.CAP_PROP_BUFFERSIZE,1)
        while not stop.is_set():
            t=time.monotonic()
            ok,img=cap.read()
            if not ok: raise OSError("Lecture OV4689 interrompue")
            if not eveille.is_set(): continue
            gris=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
            h,w=gris.shape
            rects=visages.detectMultiScale(gris,1.15,5,minSize=(32,32))
            if len(rects):
                centres=[(2*(x+dx/2)/w-1,2*(y+dy/2)/h-1) for x,y,dx,dy in rects]
                publier("visages",centres,t)
            stop.wait(.08)
    finally:
        cap.release()


def executer(config,simulation=False):
    robot=ApercuPollen(durees_cycle=(8.3,29.4))
    materiel=None
    optique=config["camera"]["optique"]
    if (len(optique)!=4 or not all(math.isfinite(x) for x in optique)
            or min(optique[:2])<=0 or config["flex"]["sens"] not in (-1,1)):
        raise ValueError("Étalonnage de la caméra ou de la Flex invalide")
    if not simulation:
        from moteurs_pi import MoteursPi
        materiel=MoteursPi(config,robot)
    pilote=PiloteLocal(robot,materiel)
    stop=threading.Event()
    eveille=threading.Event()
    demandes=queue.SimpleQueue()
    capteurs={}
    verrou=threading.Lock()
    def publier(type_,valeur,t):
        if type_=="parole":
            demandes.put(valeur)
        else:
            with verrou: capteurs[type_]=(t,valeur)
    def surveiller(fn):
        while not stop.is_set():
            try: fn(config,publier,stop,eveille)
            except Exception:
                logging.exception("Périphérique %s indisponible",fn.__name__)
                stop.wait(3)
    for fn in (micro,direction,camera):
        threading.Thread(target=surveiller,args=(fn,),daemon=True).start()
    arret=threading.Event()
    for sig in (signal.SIGTERM,signal.SIGINT):
        signal.signal(sig,lambda *_:arret.set())
    try:
        while not stop.is_set():
            t=time.monotonic()
            with verrou:
                lot=capteurs.copy()
                capteurs.clear()
            for typ,(instant,val) in sorted(lot.items(),key=lambda item:item[1][0]):
                if typ=="direction":
                    pilote.vers_voix(val,instant,t)
                else:
                    # Choisir le visage le plus proche de la direction sonore.
                    r=pilote._rotation_au(instant,t)
                    if r is not None:
                        fx,fy,cx,cy=optique
                        def erreur(pt):
                            v=r @ [1.,-(pt[0]-cx)/fx,-(pt[1]-cy)/fy]
                            angle=math.degrees(math.atan2(v[1],v[0]))
                            cible = pilote.azimut_son if pilote.azimut_son is not None else pilote.azimut
                            return abs((angle-cible+180)%360-180)
                        pt=min(val,key=erreur)
                        pilote.vers_visage(*pt,instant,t,optique=optique)
            try: demande=demandes.get_nowait()
            except queue.Empty: demande=None
            if arret.is_set(): demande="DODO"
            ancien=robot.etat
            pilote.avancer(demande)
            if arret.is_set() and robot.etat=="endormi": break
            if ancien!=robot.etat: logging.info("Reachy %s",robot.etat)
            if robot.etat=="éveillé": eveille.set()
            else: eveille.clear()
            stop.wait(max(0,.02-(time.monotonic()-t)))
    finally:
        stop.set()
        if materiel: materiel.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("configuration",type=Path)
    parser.add_argument("--simulation",action="store_true",help="Tester les périphériques avec MuJoCo, sans alimenter les servos")
    parser.add_argument("--tete-posee",action="store_true",help="Confirmer la position de départ sur la coque")
    args=parser.parse_args()
    if not args.simulation and not args.tete_posee: parser.error("Démarrer tête posée avec --tete-posee")
    logging.basicConfig(level=logging.INFO)
    executer(json.loads(args.configuration.read_text(encoding="utf-8")),args.simulation)
