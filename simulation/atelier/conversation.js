"use strict";
const fournisseur = element("provider");
const voixActive = () => Boolean(fournisseur.value);
let historique = [], generationVoix = 0, requeteVoix, lectureVoix, priseVoix, voixOccupee = false;
const statutVoix = msg => { element("voice-status").textContent = msg; };

function libererPrise() {
  const prise = priseVoix;
  priseVoix = null;
  if (prise) {
    clearTimeout(prise.timer);
    prise.stream?.getTracks().forEach(track=>track.stop());
    prise.node?.disconnect();
    prise.ctx?.close().catch(()=>{});
  }
  element("record-voice").textContent = t("Parler au micro");
  return prise;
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
  arreterVoix(); historique = []; element("voice-key").value = "";
  activeSound?.pause(); activeSound = null;
  const local = fournisseur.value === "local";
  element("local-label").hidden = !local;
  element("key-label").hidden = local;
  element("gemini-label").hidden = fournisseur.value !== "gemini";
  element("voice-settings").hidden = !voixActive();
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
async function parler(profil, audio = "") {
  if (!voixActive() || voixOccupee || priseVoix) return;
  if (etat?.mode !== "éveillé") { statutVoix(t("Réveille Reachy pour discuter.")); return; }
  let phrase = element("phrase").value.trim();
  if (!audio && !phrase && !profil) { element("phrase").focus(); return; }
  const provider = fournisseur.value;
  const key = provider === "local" ? "" : element("voice-key").value.trim();
  if (provider !== "local" && !key) { statutVoix(t("Renseigne ta clé personnelle dans l’Atelier.")); return; }
  const style = element("delivery").value;
  const geste = profil || emotions.find(e=>e.command === (style === "soir" ? "CALME" : style === "jeu" ? "JOIE" : "ATTENTION"));
  if (!phrase && !audio) phrase = "Réagis au dernier échange avec l’émotion demandée. Si le dialogue débute, propose une courte ouverture.";
  const ticket = ++generationVoix;
  const modeleInitial = etat.pollen;
  voixOccupee = true;
  const controller = requeteVoix = new AbortController();
  element("stop-voice").hidden = false;
  statutVoix(t("Reachy prépare sa réponse…"));
  try {
    const params = {provider,key, model:element("voice-model").value.trim(),url:element("voice-server").value.trim(),
      text:audio ? "" : phrase, audio, emotion:profil?.command, style, lang:activeLanguage,
      history:historique.join("\n"), hour:new Date().getHours()};
    const r = await fetch("/conversation",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(params),signal:controller.signal});
    if (!r.ok) throw Error((await r.text()) || t("Serveur vocal indisponible."));
    const data = await r.json();
    if (ticket !== generationVoix || etat?.mode !== "éveillé" || etat.pollen !== modeleInitial) return;
    if (profil?.son) await jouerVoix("/signature-"+profil.son+".wav",ticket);
    if (ticket !== generationVoix || etat?.mode !== "éveillé") return;
    statutVoix(data.text);
    await jouerVoix("data:audio/wav;base64,"+data.wav,ticket,()=>{ if (geste) commander(geste.command); });
    if (ticket !== generationVoix) return;
    historique.push("Personne : "+(audio ? data.heard || "(tour parlé)" : phrase),"Reachy : "+data.text);
    historique = historique.slice(-8);
    if (!audio) element("phrase").value="";
  } catch (e) {
    if (ticket === generationVoix) statutVoix(e.message);
  } finally {
    if (ticket === generationVoix) {
      voixOccupee = false; requeteVoix = null; lectureVoix = null; element("stop-voice").hidden=true;
    }
  }
}
element("send-voice").onclick = ()=>parler();
function envoyerPrise() {
  const prise = libererPrise();
  element("stop-voice").hidden=true;
  if (!prise?.blocs.length) { statutVoix(t("Aucun son enregistré.")); return; }
  const morceaux = prise.blocs.map(bloc=>String.fromCharCode(...new Uint8Array(bloc)));
  parler(null,btoa(morceaux.join("")));
}
element("record-voice").onclick = async () => {
  if (priseVoix) { if (priseVoix.node) envoyerPrise(); return; }
  if (voixOccupee) return;
  if (etat?.mode !== "éveillé") { statutVoix(t("Réveille Reachy pour discuter.")); return; }
  if (fournisseur.value !== "local" && !element("voice-key").value.trim()) { statutVoix(t("Renseigne ta clé personnelle dans l’Atelier.")); return; }
  const rate = fournisseur.value === "gemini" ? 16000 : 24000;
  const prise = priseVoix = {blocs:[]};
  element("stop-voice").hidden=false;
  try {
    const id = element("audio-input").value;
    const stream = await navigator.mediaDevices.getUserMedia({audio:{deviceId:id ? {exact:id} : undefined,channelCount:1,echoCancellation:true}});
    if (priseVoix !== prise) { stream.getTracks().forEach(track=>track.stop()); return; }
    prise.stream = stream;
    const ctx = prise.ctx = new AudioContext({sampleRate:rate});
    await ctx.audioWorklet.addModule("/pcm.js");
    if (priseVoix !== prise) return;
    const node = prise.node = new AudioWorkletNode(ctx,"pcm-capture");
    const silence = ctx.createGain(); silence.gain.value=0;
    ctx.createMediaStreamSource(stream).connect(node).connect(silence).connect(ctx.destination);
    node.port.onmessage = ev=>{
      if (priseVoix===prise && (prise.blocs.length+1)*2048 <= rate*15) prise.blocs.push(ev.data);
    };
    await ctx.resume();
    if (priseVoix !== prise) return;
    element("record-voice").textContent=t("Envoyer ma phrase");
    statutVoix(t("À toi de parler…"));
    prise.timer=setTimeout(envoyerPrise,15000);
  } catch (e) {
    if (priseVoix === prise) { arreterVoix(); statutVoix(e.message); }
  }
};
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
