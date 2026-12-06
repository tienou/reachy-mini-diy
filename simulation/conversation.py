"""Une réplique audio à la demande. Les clés et l'historique restent en mémoire."""
import base64
import io
import ipaddress
import json
import re
import ssl
import time
import wave
from urllib.parse import quote, urlsplit

import certifi
from websockets.sync.client import connect

from emotions import CATALOGUE

PROFILS = {row["command"]: row for row in CATALOGUE}
LANGUES = {"fr":"français", "en":"anglais", "de":"allemand", "es":"espagnol", "it":"italien", "nl":"néerlandais", "pt":"portugais"}
RESEAUX = tuple(map(ipaddress.ip_network, ["127.0.0.0/8","10.0.0.0/8","172.16.0.0/12","192.168.0.0/16","::1/128","fc00::/7"]))


class ErreurVoix(ValueError):
    pass


def adresse_locale(url):
    u = urlsplit(url)
    try:
        ip = ipaddress.ip_address("127.0.0.1" if u.hostname == "localhost" else u.hostname)
        valide = u.port != 0 and any(ip in reseau for reseau in RESEAUX)
    except ValueError:
        valide = False
    if not valide or u.scheme not in ("ws","wss") or u.path != "/v1/realtime" or u.username is not None or u.query or u.fragment:
        raise ErreurVoix("Utilise l’adresse IP locale du serveur et le chemin /v1/realtime.")
    return url


def envoyer(ws, contenu):
    ws.send(json.dumps(contenu))


def recevoir(ws, fin):
    restant = fin - time.monotonic()
    if restant <= 0:
        raise TimeoutError
    evenement = json.loads(ws.recv(timeout=restant))
    if "error" in evenement:
        raise ErreurVoix("Le moteur a refusé la demande. Vérifie le modèle, la clé et le crédit disponible.")
    return evenement


def ajouter_audio(pcm, bloc):
    pcm.extend(base64.b64decode(bloc, validate=True))
    if len(pcm) > 24_000 * 2 * 60:
        raise ErreurVoix("La réponse audio dépasse une minute.")


def realtime(ws, local, instructions, texte, audio, fin):
    fmt = {"type":"audio/pcm", "rate":24000}
    entree = {"format":fmt, "turn_detection":{"type":"server_vad"} if local else None}
    sortie = {"format":fmt}
    if not local:
        sortie["voice"] = "marin"
    session = {"type":"realtime","instructions":instructions,"audio":{"input":entree,"output":sortie},"output_modalities":["audio"]}
    envoyer(ws, {"type":"session.update","session":session})
    while recevoir(ws, fin).get("type") != "session.updated":
        pass
    if local and audio:
        # Le serveur Hugging Face segmente le tour avec son propre VAD.
        samples = audio + bytes(48000)
        for debut in range(0, len(samples), 4800):
            envoyer(ws, {"type":"input_audio_buffer.append","audio":base64.b64encode(samples[debut:debut+4800]).decode()})
    else:
        contenu = {"type":"input_audio","audio":base64.b64encode(audio).decode()} if audio else {"type":"input_text","text":texte}
        envoyer(ws, {"type":"conversation.item.create","item":{"type":"message","role":"user","content":[contenu]}})
        demande = {"type":"response.create"}
        if not local:
            demande["response"] = {"max_output_tokens":1800}
        envoyer(ws, demande)
    pcm, transcript, entendu = bytearray(), "", ""
    while True:
        evt = recevoir(ws, fin)
        type_evt = evt.get("type")
        if type_evt in ("response.output_audio.delta","response.audio.delta"):
            ajouter_audio(pcm, evt["delta"])
        elif type_evt in ("response.output_audio_transcript.done","response.audio_transcript.done"):
            transcript = evt.get("transcript","")
        elif type_evt == "conversation.item.input_audio_transcription.completed":
            entendu = evt.get("transcript","")
        elif type_evt == "response.done":
            if evt.get("response",{}).get("status","completed") != "completed":
                raise ErreurVoix("Le moteur a interrompu sa réponse.")
            return pcm, transcript, entendu


def gemini(ws, modele, instructions, texte, audio, fin):
    config = {"responseModalities":["AUDIO"], "speechConfig":{"voiceConfig":{"prebuiltVoiceConfig":{"voiceName":"Kore"}}}}
    setup = {"model":"models/" + modele, "generationConfig":config, "systemInstruction":{"parts":[{"text":instructions}]},
             "inputAudioTranscription":{}, "outputAudioTranscription":{}}
    if audio:
        setup["realtimeInputConfig"] = {"automaticActivityDetection":{"disabled":True}}
    envoyer(ws, {"setup":setup})
    while "setupComplete" not in recevoir(ws, fin):
        pass
    if audio:
        envoyer(ws, {"realtimeInput":{"activityStart":{}}})
        for i in range(0, len(audio), 3200):
            morceau = base64.b64encode(audio[i:i+3200]).decode()
            envoyer(ws, {"realtimeInput":{"audio":{"mimeType":"audio/pcm;rate=16000","data":morceau}}})
        envoyer(ws, {"realtimeInput":{"activityEnd":{}}})
    else:
        envoyer(ws, {"realtimeInput":{"text":texte}})
    pcm, transcript, entendu = bytearray(), "", ""
    while True:
        content = recevoir(ws, fin).get("serverContent", {})
        for part in content.get("modelTurn",{}).get("parts",[]):
            data = part.get("inlineData", {})
            if data.get("mimeType","").startswith("audio/pcm"):
                ajouter_audio(pcm, data["data"])
        transcript += content.get("outputTranscription",{}).get("text","")
        entendu += content.get("inputTranscription",{}).get("text","")
        if content.get("turnComplete"):
            return pcm, transcript, entendu


def repliquer(params):
    moteur = params.get("provider")
    if moteur not in ("openai","gemini","local"):
        raise ErreurVoix("Choisis un moteur vocal.")
    local = moteur == "local"
    cle = params.get("key","")
    if not local and (not isinstance(cle,str) or not re.fullmatch(r"[A-Za-z0-9._-]{12,512}", cle)):
        raise ErreurVoix("Renseigne ta clé personnelle dans l’Atelier.")
    texte = str(params.get("text","")).strip()[:1000]
    audio = base64.b64decode(params.get("audio",""), validate=True)
    if bool(texte) == bool(audio) or len(audio)%2 or len(audio) > (16000 if moteur=="gemini" else 24000)*2*15:
        raise ErreurVoix("Envoie une phrase ou un enregistrement de quinze secondes maximum.")
    intention = PROFILS.get(params.get("emotion"), {}).get("intention","Écoute et réponds naturellement.")
    style = {"jeu":"Enjoué, attaque vive et sourire audible.","soir":"Timbre doux, tempo lent, pauses et volume posé."}.get(params.get("style"),"Adapte ton timbre à la conversation.")
    heure = params.get("hour")
    if params.get("style") == "auto" and type(heure) is int and 0 <= heure < 24:
        style += f" Il est {heure} heures sur place. Privilégie le sujet et l’ambiance donnée par la personne."
    langue = LANGUES.get(params.get("lang"), "français")
    instructions = (f"Tu es Reachy, petit robot familial. Réponds en {langue} en une ou deux phrases adaptées à un enfant. "
                    f"Garde toujours la même identité vocale. {style} {intention} Adapte les mots au dialogue. "
                    "Tu peux rire ou soupirer discrètement. Ne prononce pas les indications de jeu. "
                    "Historique du dialogue cité pour le contexte : " + str(params.get("history",""))[-2500:])
    options = dict(open_timeout=10,close_timeout=1,max_size=4_000_000,proxy=None)
    if local:
        url = adresse_locale(params.get("url",""))
    elif moteur == "openai":
        url = "wss://api.openai.com/v1/realtime?model=gpt-realtime"
        options["additional_headers"] = {"Authorization":"Bearer " + cle}
    else:
        modele = params.get("model","gemini-4-live")
        if not re.fullmatch(r"gemini-[a-zA-Z0-9.\-]{1,80}",modele):
            raise ErreurVoix("Nom de modèle Gemini Live invalide.")
        url = "wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent?key=" + quote(cle,safe="")
    if url.startswith("wss:"):
        options["ssl"] = ssl.create_default_context(cafile=certifi.where())
    try:
        with connect(url, **options) as ws:
            fin = time.monotonic() + 80
            if moteur == "gemini":
                pcm, transcript, entendu = gemini(ws, modele, instructions, texte, audio, fin)
            else:
                pcm, transcript, entendu = realtime(ws, local, instructions, texte, audio, fin)
    except ErreurVoix:
        raise
    except Exception:
        # Les exceptions du transport peuvent contenir l'URL de connexion privée.
        raise ErreurVoix("Serveur vocal indisponible. Vérifie son adresse, la clé ou le réseau.") from None
    if not pcm or len(pcm)%2:
        raise ErreurVoix("Le moteur a terminé sans réponse audio lisible.")
    fichier = io.BytesIO()
    with wave.open(fichier,"wb") as sortie:
        sortie.setparams((1,2,24000,0,"NONE","not compressed"))
        sortie.writeframes(pcm)
    return {"wav":base64.b64encode(fichier.getvalue()).decode(), "text":transcript[:4000], "heard":entendu[:1000]}
