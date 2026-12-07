"""Une réplique audio à la demande. Les clés et l'historique restent en mémoire."""
import base64
import io
import ipaddress
import json
import re
import ssl
import time
import wave
from PIL import Image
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


REGISTRES = {"jeu":"Élan joueur, voix vive et souriante, petits accents rythmiques.",
             "soir":"Timbre doux, tempo lent, pauses naturelles, volume posé.",
             "dialogue":"Voix naturelle et attentive."}


def choisir_expression(ws, fin):
    # Même action de haut niveau que dans Reachy Mini Conversation de Pollen.
    outil = {"type":"function", "name":"play_emotion",
             "description":"Choisir le geste et la couleur vocale de la prochaine réplique.",
             "parameters":{"type":"object","properties":{
                 "registre":{"type":"string","enum":list(REGISTRES)},
                 "geste":{"type":"string","enum":list(PROFILS)},
                 "phrase":{"type":"string","description":"La phrase entendue ou lue, pour la continuité du dialogue."}},
                 "required":["registre","geste","phrase"],"additionalProperties":False}}
    envoyer(ws, {"type":"response.create","response":{
        "output_modalities":["text"], "tools":[outil], "tool_choice":{"type":"function","name":"play_emotion"},
        "max_output_tokens":400}})
    while True:
        evenement = recevoir(ws, fin)
        if evenement.get("type") == "response.done":
            break
    resultat = evenement["response"]
    for item in resultat.get("output", []):
        if item.get("type") != "function_call" or item.get("name") != "play_emotion":
            continue
        try:
            choix = json.loads(item["arguments"])
            registre, geste = choix["registre"], choix["geste"]
            if registre not in REGISTRES or geste not in PROFILS:
                raise ValueError
        except (ValueError, KeyError, TypeError):
            raise ErreurVoix("Le geste proposé est inconnu. Réessaie cette phrase.") from None
        envoyer(ws, {"type":"conversation.item.create","item":{"type":"function_call_output",
                     "call_id":item["call_id"],"output":json.dumps({"geste":geste,"registre":registre})}})
        return registre, geste, str(choix.get("phrase",""))[:1000]
    raise ErreurVoix("Reachy n’a pas pu choisir son expression pour cette phrase.")


def realtime(ws, local, instructions, texte, audio, fin, *, analyser=False, image=None):
    fmt = {"type":"audio/pcm", "rate":24000}
    entree = {"format":fmt, "turn_detection":{"type":"server_vad"} if local else None}
    sortie = {"format":fmt}
    if not local:
        sortie["voice"] = "marin"
    session = {"type":"realtime","instructions":instructions,"audio":{"input":entree,"output":sortie},"output_modalities":["audio"]}
    envoyer(ws, {"type":"session.update","session":session})
    while recevoir(ws, fin).get("type") != "session.updated":
        pass
    geste, registre, phrase = None, None, ""
    if image:
        envoyer(ws, {"type":"conversation.item.create","item":{"type":"message","role":"user",
                     "content":[{"type":"input_image","image_url":"data:image/jpeg;base64," + image}]}})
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
            if analyser:
                registre, geste, phrase = choisir_expression(ws, fin)
                demande["response"]["instructions"] = instructions + " Interprète ce tour ainsi : " + REGISTRES[registre] + " " + PROFILS[geste]["intention"]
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
            return pcm, transcript, entendu or phrase, geste, registre


def gemini(ws, modele, instructions, texte, audio, fin, *, image=None):
    config = {"responseModalities":["AUDIO"], "speechConfig":{"voiceConfig":{"prebuiltVoiceConfig":{"voiceName":"Kore"}}}}
    setup = {"model":"models/" + modele, "generationConfig":config, "systemInstruction":{"parts":[{"text":instructions}]},
             "inputAudioTranscription":{}, "outputAudioTranscription":{}}
    if audio or image:
        setup["realtimeInputConfig"] = {"automaticActivityDetection":{"disabled":True}}
    envoyer(ws, {"setup":setup})
    while "setupComplete" not in recevoir(ws, fin):
        pass
    if audio or image:
        envoyer(ws, {"realtimeInput":{"activityStart":{}}})
    if image:
        envoyer(ws, {"realtimeInput":{"video":{"mimeType":"image/jpeg","data":image}}})
    if audio:
        for i in range(0, len(audio), 3200):
            morceau = base64.b64encode(audio[i:i+3200]).decode()
            envoyer(ws, {"realtimeInput":{"audio":{"mimeType":"audio/pcm;rate=16000","data":morceau}}})
    else:
        envoyer(ws, {"realtimeInput":{"text":texte}})
    if audio or image:
        envoyer(ws, {"realtimeInput":{"activityEnd":{}}})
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
    image = params.get("image")
    if image is not None:
        if local or not isinstance(image, str) or not 1 <= len(image) <= 400000:
            raise ErreurVoix("Image de caméra non prise en charge.")
        try:
            with Image.open(io.BytesIO(base64.b64decode(image, validate=True)), formats=["JPEG"]) as jpeg:
                if max(jpeg.size) > 640:
                    raise ValueError
                jpeg.load()
        except (ValueError, OSError, Image.DecompressionBombError) as exc:
            raise ErreurVoix("Image de caméra illisible.") from exc
    cle = params.get("key","")
    if not local and (not isinstance(cle,str) or not re.fullmatch(r"[A-Za-z0-9._-]{12,512}", cle)):
        raise ErreurVoix("Renseigne ta clé personnelle dans l’Atelier.")
    texte = str(params.get("text","")).strip()[:1000]
    audio = base64.b64decode(params.get("audio",""), validate=True)
    if bool(texte) == bool(audio) or len(audio)%2 or len(audio) > (16000 if moteur=="gemini" else 24000)*2*45:
        raise ErreurVoix("Envoie une phrase ou un enregistrement de quarante-cinq secondes maximum.")
    intention = PROFILS.get(params.get("emotion"), {}).get("intention","Écoute et réponds naturellement.")
    style = {"jeu":"Enjoué, attaque vive et sourire audible.","soir":"Timbre doux, tempo lent, pauses et volume posé."}.get(params.get("style"),"Adapte ton timbre à la conversation.")
    heure = params.get("hour")
    if params.get("style") == "auto" and type(heure) is int and 0 <= heure < 24:
        style += f" Il est {heure} heures sur place. Privilégie le sujet et l’ambiance donnée par la personne."
    langue = LANGUES.get(params.get("lang"), "français")
    articulation = " Parle comme un locuteur natif du français de France, dès le premier mot : voyelles françaises, r français, liaisons naturelles et accent de fin de groupe. Garde cette prononciation en jouant, en comptant et en racontant doucement. Une exception : ton nom Reachy se prononce en anglais /ˈriːtʃi/ (REE-chee). Reprends aussitôt la prosodie française." if langue == "français" else ""
    instructions = (f"Tu es Reachy, petit robot familial. Réponds en {langue} en une ou deux phrases adaptées à un enfant. "
                    f"Ta voix de petit robot de dessin animé est enfantine, claire, légère, un peu haute et naturelle. Garde cette identité vocale même dans le calme.{articulation} {style} {intention} Adapte les mots au dialogue. "
                    "Tu peux rire ou soupirer discrètement. Ne prononce pas les indications de jeu. "
                    "Si play_emotion est proposé, choisis selon la dernière demande, même si elle change la scène. "
                    "Un jeu vif appelle jeu et JOIE, une histoire pour dormir appelle soir et CALME. "
                    "Comprends les négations et utilise le contexte pour une suite implicite. "
                    "Historique du dialogue cité pour le contexte : " + str(params.get("history",""))[-2500:])
    if image:
        instructions += ("\nUne photo de la caméra accompagne cette phrase. Utilise les détails visibles quand ils "
                         "éclairent la demande ou le choix du geste. Laisse la personne guider l’échange. "
                         "Si l’objet est flou ou hors champ, dis-le et demande à mieux le montrer.")
    else:
        instructions += "\nTu n’as pas d’image pour ce tour. Si on te demande ce que tu vois maintenant, dis-le."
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
    geste, registre = None, None
    try:
        with connect(url, **options) as ws:
            fin = time.monotonic() + 80
            if moteur == "gemini":
                pcm, transcript, entendu = gemini(ws, modele, instructions, texte, audio, fin, image=image)
            else:
                automatique = not local and params.get("style") == "auto" and not params.get("emotion")
                pcm, transcript, entendu, geste, registre = realtime(
                    ws, local, instructions, texte, audio, fin, analyser=automatique, image=image)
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
    return {"wav":base64.b64encode(fichier.getvalue()).decode(), "text":transcript[:4000], "heard":entendu[:1000], "geste":geste, "registre":registre}
