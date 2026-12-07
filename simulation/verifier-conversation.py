"""Contrats des trois transports, avec audio synthétique et serveur local éphémère."""
import base64
import io
import json
import threading
import time
import wave
from unittest.mock import patch

import numpy as np
from PIL import Image
from websockets.sync.server import serve

from apercu_pollen import ApercuPollen
from conversation import ErreurVoix, PROFILS, adresse_locale, repliquer

PCM = b"\x01\x00" * 4800
BLOC = base64.b64encode(PCM).decode()


def tester(moteur, micro, registre=None, vision=False):
    messages = []
    photo = io.BytesIO()
    Image.new("RGB", (48,32), "red").save(photo, "JPEG")
    image = base64.b64encode(photo.getvalue()).decode()
    def serveur(ws):
        def recevoir():
            msg = json.loads(ws.recv(timeout=5))
            messages.append(msg)
            return msg
        def envoyer(msg):
            ws.send(json.dumps(msg))
        config = recevoir()
        if moteur == "gemini":
            assert config["setup"]["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"] == "Kore"
            envoyer({"setupComplete":{}})
            if micro or vision:
                assert "activityStart" in recevoir()["realtimeInput"]
            if vision:
                assert recevoir()["realtimeInput"]["video"] == {"mimeType":"image/jpeg","data":image}
            if micro:
                assert "audio" in recevoir()["realtimeInput"]
                while "activityEnd" not in recevoir()["realtimeInput"]:
                    pass
            else:
                assert recevoir()["realtimeInput"]["text"] == "Bonjour"
                if vision:
                    assert "activityEnd" in recevoir()["realtimeInput"]
            envoyer({"serverContent":{"modelTurn":{"parts":[{"inlineData":{"mimeType":"audio/pcm;rate=24000","data":BLOC}}]},
                                      "outputTranscription":{"text":"Salut"},"turnComplete":True}})
        else:
            assert config["session"]["audio"]["output"].get("voice") == (None if moteur=="local" else "marin")
            envoyer({"type":"session.updated"})
            if vision:
                assert recevoir()["item"]["content"] == [{"type":"input_image","image_url":"data:image/jpeg;base64,"+image}]
            if micro and moteur == "local":
                taille = 0
                while taille < len(PCM)+48000:
                    msg = recevoir()
                    assert msg["type"]=="input_audio_buffer.append"
                    taille += len(base64.b64decode(msg["audio"]))
            else:
                bloc = recevoir()["item"]["content"][0]
                assert bloc == ({"type":"input_audio","audio":BLOC} if micro else {"type":"input_text","text":"Bonjour"})
                demande = recevoir()
                assert demande["type"] == "response.create"
                if registre:
                    assert demande["response"]["tool_choice"]["name"] == "play_emotion"
                    geste = "CALME" if registre=="soir" else "JOIE"
                    arguments = json.dumps({"registre":registre,"geste":geste,"phrase":"Bonjour"})
                    envoyer({"type":"response.done","response":{"status":"completed","output":[{
                        "type":"function_call","name":"play_emotion","call_id":"c1","arguments":arguments}]}})
                    retour = recevoir()["item"]
                    assert retour["call_id"]=="c1" and json.loads(retour["output"])["geste"]==geste
                    parler = recevoir()["response"]
                    assert "enfantine" in parler["instructions"] and "français de France" in parler["instructions"]
                    assert ("tempo lent" if registre=="soir" else "joueur") in parler["instructions"]
            envoyer({"type":"response.output_audio.delta","delta":BLOC})
            envoyer({"type":"response.output_audio_transcript.done","transcript":"Salut"})
            envoyer({"type":"response.done","response":{"status":"completed"}})
    with serve(serveur,"127.0.0.1",0) as service:
        worker = threading.Thread(target=service.serve_forever)
        worker.start()
        url = f"ws://127.0.0.1:{service.socket.getsockname()[1]}/v1/realtime"
        params = dict(provider=moteur,key="example-for-test",url=url,text="" if micro else "Bonjour",audio=BLOC if micro else "")
        if registre:
            params["style"]="auto"
        if vision:
            params["image"] = image
        try:
            if moteur == "local":
                res = repliquer(params)
            else:
                from websockets.sync.client import connect
                with patch("conversation.connect", side_effect=lambda *a,**k:connect(url,proxy=None)):
                    res = repliquer(params)
            assert res["text"]=="Salut"
            if registre:
                assert res["registre"]==registre and res["geste"]==("CALME" if registre=="soir" else "JOIE")
            with wave.open(io.BytesIO(base64.b64decode(res["wav"]))) as fichier:
                assert fichier.getframerate()==24000 and fichier.readframes(4800)==PCM
        finally:
            service.shutdown()
            worker.join()
    print(moteur, "micro" if micro else "texte", "OK")


def gestes():
    robot = ApercuPollen()
    robot.avancer("REVEIL",0.)
    robot.avancer(None,5.)
    neutre = robot.donnees.qpos.copy()
    for commande,profil in PROFILS.items():
        robot.avancer(commande, 10.)
        duree = profil["duration"]
        robot.avancer(None,10.+duree/(2*profil["cycles"]))
        assert robot.etat == commande and not np.allclose(robot.donnees.qpos, neutre), commande
        assert np.isfinite(robot.cable).all()
        robot.avancer(None,10.+duree+.0001)
        assert robot.etat == "éveillé" and np.allclose(robot.donnees.qpos,neutre,atol=.001), commande
    robot.avancer("DODO",20.)
    robot.avancer(None,25.)
    assert robot.etat=="endormi"
    robot.avancer("REVEIL",26.)
    robot.avancer(None,31.)
    assert robot.etat=="éveillé"
    print(len(PROFILS),"émotions et cycle dodo/réveil OK")


if __name__=="__main__":
    for moteur in ("local","openai","gemini"):
        for micro in (False,True):
            tester(moteur,micro)
    for url in ("ws://8.8.8.8/v1/realtime","ws://user:pass@127.0.0.1/v1/realtime","ws://192.168.1.1/other"):
        try:
            adresse_locale(url)
        except ErreurVoix:
            continue
        raise AssertionError(url)
    for registre in ("jeu","soir"):
        tester("openai",True,registre)
    for moteur in ("openai","gemini"):
        for micro in (False, True):
            tester(moteur, micro, "jeu" if moteur=="openai" else None, vision=True)
    for moteur,image in (("local",BLOC), ("openai","not-a-jpeg"), ("gemini",BLOC)):
        try:
            repliquer(dict(provider=moteur,key="example-for-test",text="Bonjour",image=image))
        except ErreurVoix:
            continue
        raise AssertionError("Image invalide acceptée")
    gestes()
