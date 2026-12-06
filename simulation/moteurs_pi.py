"""Adaptateur local USB de la Servo 2040 et coupure Q2 (BCM27)."""
import math
import time
import numpy as np

# Ordre des actionneurs MuJoCo, puis prise physique sérigraphiée.
CANAUX = (13,1,3,5,7,9,11,17,15)


class MoteursPi:
    def __init__(self, config, robot):
        from gpiozero import OutputDevice
        self.port = config["port_serie"]
        self.calibrage = []
        axes = robot.modele.jnt_qposadr[robot.modele.actuator_trnid[:,0]]
        traces = [robot.descente,robot.levee,robot.gestes["oui+"],robot.gestes["oui-"]]
        for i,canal in enumerate(CANAUX):
            table = np.asarray(config["calibrage"][str(canal)],float)
            if table.ndim!=2 or table.shape[1]!=2 or len(table)<2 or not np.isfinite(table).all():
                raise ValueError(f"Calibrage incomplet sur JR {canal}")
            angles, impulsions=table.T
            ecarts=np.diff(impulsions)
            if (np.any(np.diff(angles)<=0) or not (np.all(ecarts>0) or np.all(ecarts<0)) or
                    impulsions.min()<500 or impulsions.max()>2500):
                raise ValueError(f"Table de calibration invalide sur JR {canal}")
            plage = np.degrees(np.concatenate([q[:,axes[i]] for q in traces]))
            reserve = 9. if i==0 else 0.
            if plage.min()-reserve<angles[0] or plage.max()+reserve>angles[-1]:
                raise ValueError(f"Course mesurée insuffisante sur JR {canal}")
            self.calibrage.append(table)
        self.usb=None
        self.q2=OutputDevice(27,active_high=True,initial_value=False)

    def commande(self, ligne, attendu):
        self.usb.write((ligne+"\n").encode("ascii"))
        retour=self.usb.readline().strip()
        if retour!=attendu:
            raise OSError(f"Réponse Servo 2040 inattendue à {ligne.split()[0]} : {retour!r}")

    def preparer(self):
        import serial
        self.q2.on()
        fin=time.monotonic()+8.
        while time.monotonic()<fin:
            try:
                self.usb=serial.Serial(self.port,115200,timeout=.35,write_timeout=.35,exclusive=True)
                self.usb.reset_input_buffer()
                self.commande("ID",b"REACHY-9/1")
                return
            except OSError:
                if self.usb: self.usb.close()
                self.usb=None
                time.sleep(.15)
        self.q2.off()
        raise OSError("La Servo 2040 ne répond pas après la mise sous tension de Q2.")

    def ecrire(self, radians):
        impulsions=[]
        for angle,table in zip(radians,self.calibrage,strict=True):
            deg=math.degrees(angle)
            if not table[0,0]<=deg<=table[-1,0]:
                raise ValueError("Pose hors calibrage des MG90S")
            impulsions.append(str(round(float(np.interp(deg,*table.T)))))
        self.commande("P "+" ".join(impulsions),b"OK")

    def repos(self):
        try:
            if self.usb: self.commande("OFF",b"OK")
        finally:
            self.q2.off()
            if self.usb: self.usb.close()
            self.usb=None

    def close(self):
        try: self.repos()
        finally: self.q2.close()
