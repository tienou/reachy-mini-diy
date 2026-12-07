"use strict";
const fournisseur = element("provider");
const voixActive = () => Boolean(fournisseur.value);
const vision = element("vision");
function reglerVision() {
  vision.checked = false;
  element("vision-label").hidden = !fluxCamera || !["openai","gemini"].includes(fournisseur.value);
}
function imageDuTour() {
  const piste = fluxCamera?.getVideoTracks()[0];
  if (!vision.checked || element("vision-label").hidden || etat?.mode !== "éveillé" ||
      !piste?.enabled || piste.muted || piste.readyState !== "live" || video.readyState < 2 ||
      !video.videoWidth || !video.videoHeight) return;
  const image = document.createElement("canvas");
  const facteur = Math.min(1, 640 / Math.max(video.videoWidth, video.videoHeight));
  image.width = Math.max(1, Math.round(video.videoWidth * facteur));
  image.height = Math.max(1, Math.round(video.videoHeight * facteur));
  try {
    image.getContext("2d").drawImage(video, 0, 0, image.width, image.height);
    const jpeg = image.toDataURL("image/jpeg", .78);
    if (jpeg.startsWith("data:image/jpeg;base64,") && jpeg.length <= 400000) return jpeg.split(",")[1];
  } catch { /* Une caméra débranchée laisse la conversation vocale disponible. */ }
}
let accents = {}, dernierAccent = "", registrePrecedent = "", toursSansAccent = 0;
const catalogueAccents = fetch("/accents.json").then(r=>r.json()).then(data=>{
  accents=data;
  for (const [command, fichiers] of Object.entries(data)) {
    fichiers.forEach((nom,i)=>element("accent-choisi").add(new Option(command.toLowerCase()+" · "+(i+1),nom)));
  }
}).catch(()=>{});
element("ecouter-accent").onclick=async()=>{
  if (voixOccupee || priseVoix) return;
  arreterVoix();
  const nom=element("accent-choisi").value;
  if (nom) await jouerVoix("/accents/"+nom+".wav",generationVoix).catch(e=>statutVoix(e.message));
};
let historique = [], generationVoix = 0, requeteVoix, lectureVoix, priseVoix, voixOccupee = false;
let cleEnregistree = false;
async function gererCle(action) {
  const provider = fournisseur.value;
  const champ = element("voice-key"), info = element("key-status");
  if (!["openai","gemini"].includes(provider)) return;
  const corps = {provider,action};
  if (action === "enregistrer") corps.key=champ.value.trim();
  try {
    const rep = await fetch("/coffre-voix",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(corps)});
    if (!rep.ok) throw Error(await rep.text() || t("Coffre indisponible"));
    const statut = await rep.json();
    if (provider !== fournisseur.value) return;
    cleEnregistree = statut.enregistree;
    if (action !== "statut") champ.value="";
    element("forget-key").hidden=!cleEnregistree;
    info.textContent=cleEnregistree ? t("Clé enregistrée sur ce PC") : "";
    if (action === "enregistrer") localStorage.setItem("reachy-dernier-moteur",provider);
  } catch (e) { if (provider===fournisseur.value) info.textContent=e.message; }
}
element("save-key").onclick=()=>gererCle("enregistrer");
element("forget-key").onclick=()=>gererCle("oublier");
const statutVoix = msg => { element("voice-status").textContent = msg; };

function libererPrise() {
  const prise = priseVoix;
  priseVoix = null;
  if (prise) {
    prise.stream?.getTracks().forEach(track=>track.stop());
    if (prise.initialisee) prise.detecteur.destroy().catch(()=>{});
    if (prise.ctx?.state !== "closed") prise.ctx?.close().catch(()=>{});
  }
  element("record-voice").hidden=false;
}
function arreterVoix() {
  generationVoix++;
  requeteVoix?.abort(); requeteVoix = null;
  if (lectureVoix) { lectureVoix.pause(); lectureVoix.dispatchEvent(new Event("ended")); }
  libererPrise();
  voixOccupee = false;
  element("stop-voice").hidden = true;
  statutVoix("");
}
element("stop-voice").onclick = arreterVoix;
fournisseur.onchange = () => {
  reglerVision();
  arreterVoix(); historique = []; registrePrecedent = ""; toursSansAccent = 0; dernierAccent = ""; element("voice-key").value = "";
  activeSound?.pause(); activeSound = null;
  const local = fournisseur.value === "local";
  element("local-label").hidden = !local;
  element("key-label").hidden = local;
  element("gemini-label").hidden = fournisseur.value !== "gemini";
  element("voice-settings").hidden = !voixActive();
  cleEnregistree=false;
  element("forget-key").hidden=true;
  element("key-status").textContent="";
  if (voixActive() && !local) gererCle("statut");
  localStorage.setItem("reachy-dernier-moteur",fournisseur.value);
  statutVoix(!voixActive() ? "" : local ? t("Le serveur vocal tourne sur ton réseau.") : t("Le texte ou le micro envoyé utilise ton compte cloud."));
};
async function jouerVoix(url, ticket, onPlay) {
  const son = new Audio(url);
  lectureVoix = son;
  const sortie = element("audio-output").value;
  if (sortie && son.setSinkId) await son.setSinkId(sortie);
  if (generationVoix !== ticket) return;
  const fin = new Promise((ok,ko)=>{
    son.onended = ok;
    son.onerror = ()=>ko(Error(t("Lecture audio impossible.")));
  });
  await son.play();
  if (generationVoix !== ticket) { son.pause(); return; }
  onPlay?.();
  await fin;
  if (lectureVoix === son) lectureVoix = null;
}
async function parler(profil, audio = "", prise = null) {
  if (!voixActive() || voixOccupee || priseVoix !== prise) return;
  if (etat?.mode !== "éveillé") { statutVoix(t("Réveille Reachy pour discuter.")); return; }
  let phrase = element("phrase").value.trim();
  if (!audio && !phrase && !profil) { element("phrase").focus(); return; }
  const provider = fournisseur.value;
  const key = provider === "local" ? "" : element("voice-key").value.trim();
  if (provider !== "local" && !key && !cleEnregistree) { statutVoix(t("Renseigne ta clé personnelle dans l’Atelier.")); return; }
  const style = element("delivery").value;
  if (!phrase && !audio) phrase = "Réagis au dernier échange avec l’émotion demandée. Si le dialogue débute, propose une courte ouverture.";
  const ticket = ++generationVoix;
  const modeleInitial = etat.pollen;
  voixOccupee = true;
  const controller = requeteVoix = new AbortController();
  element("stop-voice").hidden = false;
  statutVoix(t("Reachy prépare sa réponse…"));
  try {
    const params = {provider,key,saved:cleEnregistree, model:element("voice-model").value.trim(),url:element("voice-server").value.trim(),
      text:audio ? "" : phrase, audio, emotion:profil?.command, style, lang:activeLanguage,
      history:historique.join("\n"), hour:new Date().getHours(), image:imageDuTour()};
    const r = await fetch("/conversation",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(params),signal:controller.signal});
    if (!r.ok) throw Error((await r.text()) || t("Serveur vocal indisponible."));
    const data = await r.json();
    if (ticket !== generationVoix || etat?.mode !== "éveillé" || etat.pollen !== modeleInitial) return;
    const registre = data.registre || style;
    const geste = profil || emotions.find(e=>e.command === (data.geste || (style === "soir" ? "CALME" : style === "jeu" ? "JOIE" : "ATTENTION")));
    await catalogueAccents;
    if (ticket !== generationVoix) return;
    if (geste && (profil || registre !== registrePrecedent || toursSansAccent >= 2)) {
      const fichiers=accents[geste.command] || [];
      if (fichiers.length) {
        const suivant=fichiers[(fichiers.indexOf(dernierAccent)+1)%fichiers.length];
        await jouerVoix("/accents/"+suivant+".wav", ticket);
        dernierAccent=suivant;
      }
      toursSansAccent=0;
    } else toursSansAccent++;
    registrePrecedent=registre;
    if (ticket !== generationVoix || etat?.mode !== "éveillé") return;
    const indication = {soir:t("Histoire du soir"),jeu:t("Jeu"),dialogue:t("À l’écoute")}[registre];
    statutVoix([indication,geste && t(geste.label),data.text].filter(Boolean).join(" · "));
    await jouerVoix("data:audio/wav;base64,"+data.wav,ticket,()=>{ if (geste) commander(geste.command); });
    if (ticket !== generationVoix) return;
    historique.push("Personne : "+(audio ? data.heard || "(tour parlé)" : phrase),"Reachy ("+registre+") : "+data.text);
    historique = historique.slice(-8);
    if (!audio) element("phrase").value="";
    return true;
  } catch (e) {
    if (ticket === generationVoix) statutVoix(e.message);
  } finally {
    if (ticket === generationVoix) {
      voixOccupee = false; requeteVoix = null; lectureVoix = null; element("stop-voice").hidden= !priseVoix;
    }
  }
}
element("send-voice").onclick = ()=>parler();
function encoderParole(samples, rate) {
  // Silero fournit du PCM à 16 kHz. Realtime OpenAI attend du mono à 24 kHz.
  const pcm = new Int16Array(Math.round(samples.length*rate/16000));
  for (let i=0;i<pcm.length;i++) {
    const x=i*16000/rate, j=Math.floor(x), f=x-j;
    const valeur=samples[j]*(1-f)+samples[Math.min(j+1,samples.length-1)]*f;
    pcm[i]=Math.round(Math.max(-1,Math.min(1,valeur))*32767);
  }
  const bytes=new Uint8Array(pcm.buffer), blocs=[];
  for (let i=0;i<bytes.length;i+=8192) blocs.push(String.fromCharCode(...bytes.subarray(i,i+8192)));
  return btoa(blocs.join(""));
}
const delai = ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function attendreNeutre(prise) {
  for(let i=0;i<80 && priseVoix===prise;i++) {
    if(etat?.mode==="éveillé") return true;
    if(["endormi","endormissement","pose sur appui"].includes(etat?.mode) && i>4) return false;
    await delai(100);
  }
  return false;
}
async function finDePhrase(prise, samples) {
  if(priseVoix!==prise || prise.phase!=="écoute") return;
  prise.phase="réponse";
  try {
    await prise.detecteur.pause();
    if(priseVoix!==prise) return;
    if(samples.length>45*16000) throw Error(t("Phrase trop longue. Recommence en deux phrases."));
    const ok=await parler(null,encoderParole(samples,fournisseur.value==="gemini"?16000:24000),prise);
    if(priseVoix!==prise) return;
    if(!ok) {
      const message=element("voice-status").textContent;
      arreterVoix(); statutVoix(message); return;
    }
    await delai(220);
    if(!await attendreNeutre(prise)) { if(priseVoix===prise) arreterVoix(); return; }
    prise.phase="écoute";
    await prise.detecteur.start();
    if(priseVoix===prise) statutVoix(t("À toi de parler…"));
  } catch(e) { if(priseVoix===prise) { arreterVoix(); statutVoix(e.message); } }
}
element("record-voice").onclick=async()=>{
  if(priseVoix || voixOccupee) return;
  const reglages=element("reglages-voix");
  if(!voixActive() || (fournisseur.value!=="local" && !cleEnregistree && !element("voice-key").value.trim())) {
    reglages.open=true;
    element(voixActive() ? "voice-key" : "provider").focus();
    statutVoix(t(voixActive() ? "Renseigne ta clé personnelle dans l’Atelier." : "Choisis un moteur vocal.")); return;
  }
  const prise=priseVoix={phase:"démarrage",pollen:etat?.pollen};
  element("stop-voice").hidden=false; element("record-voice").hidden=true;
  try {
    prise.ctx=new AudioContext();
    await prise.ctx.resume();
    if(priseVoix!==prise) return;
    if(etat?.mode==="endormi") { await commander("REVEIL"); }
    if(!await attendreNeutre(prise)) throw Error(t("Réveille Reachy pour discuter."));
    statutVoix(t("Ouverture du micro…"));
    const id=element("audio-input").value;
    const stream=await navigator.mediaDevices.getUserMedia({audio:{deviceId:id?{exact:id}:undefined,channelCount:1,echoCancellation:true,noiseSuppression:true}});
    if(priseVoix!==prise) { stream.getTracks().forEach(track=>track.stop()); return; }
    prise.stream=stream;
    for(const piste of stream.getAudioTracks()) piste.onended=()=>{ if(priseVoix===prise) { arreterVoix(); statutVoix(t("Micro indisponible")); } };
    let compte=0;
    const detecteur=await vad.MicVAD.new({
      model:"v5",baseAssetPath:"/vad/",onnxWASMBasePath:location.origin+"/vad/",
      ortConfig:ort=>{ort.env.wasm.numThreads=1; ort.env.wasm.proxy=false;},
      audioContext:prise.ctx, startOnLoad:false,
      getStream:async()=>stream,
      pauseStream:async()=>{stream.getAudioTracks().forEach(track=>track.enabled=false);},
      resumeStream:async()=>{stream.getAudioTracks().forEach(track=>track.enabled=true);return stream;},
      redemptionMs:900,preSpeechPadMs:300,minSpeechMs:220,submitUserSpeechOnPause:false,
      onSpeechStart:()=>{compte=1;},
      onSpeechRealStart:()=>{if(priseVoix===prise && prise.phase==="écoute") statutVoix(t("Je t’écoute…"));},
      onVADMisfire:()=>{compte=0;},
      onFrameProcessed:()=>{if(compte && ++compte>1400 && priseVoix===prise) {
        arreterVoix(); statutVoix(t("Phrase trop longue. Recommence en deux phrases."));
      }},
      onSpeechEnd:samples=>{compte=0; void finDePhrase(prise,samples);}
    });
    prise.detecteur=detecteur;
    if(priseVoix!==prise) { await detecteur.model.release(); return; }
    await detecteur.start();
    prise.initialisee=true;
    if(priseVoix!==prise) {await detecteur.destroy();return;}
    prise.phase="écoute"; reglages.open=false;
    statutVoix(t("À toi de parler…"));
  } catch(e) {
    if(priseVoix===prise) { arreterVoix(); statutVoix(e.message); }
  }
};
window.verifierConversation = s=>{
  if(priseVoix && (s.pollen!==priseVoix.pollen ||
      (priseVoix.phase!=="démarrage" && ["endormissement","pose sur appui","endormi"].includes(s.mode)))) arreterVoix();
};
window.addEventListener("pagehide", arreterVoix);
const moteurSauve=localStorage.getItem("reachy-dernier-moteur");
if(["openai","gemini","local"].includes(moteurSauve)) {
  fournisseur.value=moteurSauve; fournisseur.onchange();
} else if(moteurSauve===null) {
  // La fenêtre de bureau reçoit un nouveau port à chaque démarrage.
  Promise.all(["openai","gemini"].map(async provider=>{
    const r=await fetch("/coffre-voix",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({provider,action:"statut"})});
    return r.ok && (await r.json()).enregistree ? provider : null;
  })).then(valeurs=>{
    const disponibles=valeurs.filter(Boolean);
    if(!fournisseur.value && disponibles.length===1 && localStorage.getItem("reachy-dernier-moteur")===null) {
      fournisseur.value=disponibles[0]; fournisseur.onchange();
    }
  }).catch(()=>{});
}
const cinema = element("cinema"), film = element("film");
let filmUrl;
async function ecouterScene() {
  arreterVoix();
  if (!cinema.open) cinema.showModal();
  try {
    if (!filmUrl) {
      const rep = await fetch("/conversation-reachy.mp4");
      if (!rep.ok) throw Error(t("Lecture audio impossible."));
      filmUrl = URL.createObjectURL(await rep.blob());
    }
    if (!cinema.open) return;
    if (film.src!==filmUrl) film.src=filmUrl;
    film.currentTime=0;
    if (film.setSinkId) await film.setSinkId(element("audio-output").value);
    await film.play();
  } catch (e) { if (cinema.open) { cinema.close(); incident(e.message); } }
}
cinema.onclose=()=>film.pause();
element("demo").onclick=ecouterScene;
if (new URLSearchParams(location.search).get("ecouter")==="1") ecouterScene();
