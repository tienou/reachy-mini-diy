"use strict";
const element = id => document.getElementById(id);
let etat, enLigne = false;
const modes = {"éveillé":"Éveillé", hochement:"Il dit oui", endormissement:"Il s’endort", "pose sur appui":"Il se pose", endormi:"Il dort", réveil:"Il se réveille"};
const actions = [...document.querySelectorAll("[data-act]")];
const vues = [...document.querySelectorAll("[data-vue]")];
let emotions = [], emotionLang, activeSound, soundMode;
function emotionPanel() {
  const family = element("famille"), selected = family.value;
  const families = [...new Set(emotions.map(e=>e.family))];
  family.replaceChildren(...families.map(name=>new Option(t(name),name)));
  if (families.includes(selected)) family.value=selected;
  element("gestes-emotion").replaceChildren(...emotions.filter(e=>e.family===family.value).map(e=>{
    const b=document.createElement("button"); b.textContent=t(e.label);
    b.disabled=etat?.mode!=="éveillé"; b.onclick=()=>voixActive() ? parler(e) : commander(e.command); return b;
  }));
  emotionLang=activeLanguage;
}
element("famille").onchange=emotionPanel;
fetch("/emotions.json").then(r=>r.json()).then(list=>{emotions=list;emotionPanel();}).catch(()=>{});
function emotionSound(emotion,s) {
  if (soundMode!==s.mode) {
    activeSound?.pause(); activeSound=null; soundMode=s.mode;
    if (emotion?.audio && !voixActive()) {
      const sound=activeSound=new Audio("/emotions/"+emotion.file+".ogg");
      (async()=>{
        const sink=element("audio-output").value;
        if(sink) await sound.setSinkId(sink);
        if(activeSound!==sound) return;
        sound.currentTime=s.tempsEmotion||0;
        await sound.play();
      })().catch(e=>{if(activeSound===sound && e.name!=="NotAllowedError") incident(t("Sortie son")+" · "+e.message);});
    }
  } else if(activeSound && !activeSound.paused && Math.abs(activeSound.currentTime-s.tempsEmotion)>.35) {
    activeSound.currentTime=s.tempsEmotion;
  }
}
function incident(message) {
  element("incident").textContent = message;
  element("incident").hidden = !message;
}
async function commander(action) {
  try {
    if (action === "MICRO_ON" && window.reachyDesktop && !await window.reachyDesktop.allowMicrophone()) {
      incident(t("Autorise le microphone dans les réglages système."));
      return;
    }
    const r = await fetch("/commander", {method:"POST", body:action});
    if (!r.ok) throw Error();
    return true;
  } catch { incident(t("Commande non reçue. Vérifie que le simulateur est ouvert.")); return false; }
}
actions.forEach(b => b.onclick = () => commander(b.dataset.act));
const groupesCouleurs = document.querySelectorAll("#couleurs-pieces fieldset");
element("rotules").onchange = e => commander("ROTULES_" + e.target.value);
element("iris").onchange = e => commander("IRIS_" + e.target.value);
function afficherNuancier(groupe, s) {
  const zone = groupe.dataset.zone;
  const nuancier = groupe.querySelector(".nuancier");
  if (!nuancier.children.length) {
    for (const [id, [, hex]] of Object.entries(s.palette)) {
      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = zone;
      radio.value = id;
      radio.style.setProperty("--teinte", hex);
      radio.onchange = () => commander("TEINTE_" + zone + "_" + id);
      nuancier.append(radio);
    }
  }
  for (const radio of nuancier.children) {
    const nom = t(s.palette[radio.value][0]);
    radio.title = nom;
    radio.setAttribute("aria-label", nom);
    radio.checked = radio.value === s.couleurs[zone];
    if (radio.checked && groupe.querySelector("output").textContent !== nom) groupe.querySelector("output").textContent = nom;
  }
}
const choixCables = element("cables");
choixCables.onchange = () => commander("CABLE_" + choixCables.value);
const lacetJR = element("lacet-jr");
lacetJR.oninput = () => {
  element("angle-jr").value = lacetJR.value + "°";
  envoyerVue("JR_" + lacetJR.value, "lacet-jr");
};
let menuCables;
function afficherChoixCables(etat) {
  const catalogue = etat.catalogueCables;
  if (!catalogue) return;
  const menu = activeLanguage + ":" + etat.rotules;
  if (menuCables !== menu) {
    choixCables.replaceChildren(new Option(t("Aucun câble"), "AUCUN"), new Option(t("Tous les câbles"), "TOUS"));
    choixCables.add(new Option(t("Guide JR du plateau"), "GUIDE_JR"));
    if (Object.values(catalogue).some(c => c.complet)) choixCables.add(new Option("Servo 2040 · 9 JR + USB jusqu’aux connecteurs", "CORDONS_SERVO"));
    if (Object.values(catalogue).some(c => c.complet)) choixCables.add(new Option("Antennes · JR15, JR17 et nappe reSpeaker", "ANTENNES_FPC"));
    if (catalogue.ENTREE_USB) choixCables.add(new Option("Servo 2040 · JR + USB (32 mm)", "ENTREES_SERVO"));
    for (const [id, cable] of Object.entries(catalogue)) {
      const nom = cable.nom ? t(cable.nom) : t(cable.de) + " → " + t(cable.vers);
      choixCables.add(new Option(nom + (cable.option ? " (" + t("option") + ")" : ""), id));
    }
    const multiple = new Option(t("Sélection multiple"), "MULTIPLE");
    multiple.disabled = multiple.hidden = true;
    choixCables.add(multiple);
    menuCables = menu;
    choixCables.disabled = false;
  }
  const actifs = etat.cables;
  element("reglage-guide-jr").hidden = !etat.guideJR;
  if (etat.guideJR && document.activeElement !== lacetJR) {
    lacetJR.value = etat.lacetJR;
    element("angle-jr").value = etat.lacetJR + "°";
  }
  choixCables.value = etat.guideJR ? "GUIDE_JR" : !actifs.length ? "AUCUN" : actifs.length === 1 ? actifs[0] :
    actifs.length === Object.keys(catalogue).length ? "TOUS" :
    actifs.length === 3 && actifs.includes("FPC") && actifs.filter(id=>catalogue[id]?.complet && /JR(15|17)$/.test(catalogue[id].de)).length === 2 ? "ANTENNES_FPC" :
    actifs.length === 10 && actifs.every(id=>catalogue[id]?.complet) ? "CORDONS_SERVO" :
    actifs.length === 10 && actifs.every(id=>id.startsWith("ENTREE_")) ? "ENTREES_SERVO" : "MULTIPLE";
}
element("electronique").onchange = e => commander(e.target.checked ? "ELECTRONIQUE_ON" : "ELECTRONIQUE_OFF");
element("interieur").onchange = e => commander(e.target.checked ? "INTERIEUR_ON" : "INTERIEUR_OFF");
const cibleVue = element("robot");
let anglesVue = [145,-12,0], gesteVue, envoiVue;
const attentesVue = new Map();
async function envoyerVue(action, type = "orientation") {
  attentesVue.set(type, action);
  if (envoiVue) return;
  envoiVue = true;
  try {
    while (attentesVue.size) {
      const [type, prochaine] = attentesVue.entries().next().value;
      attentesVue.delete(type);
      await commander(prochaine);
    }
  } finally { envoiVue = false; }
}
let zoomVue = 100;
function afficherZoom(valeur) {
  zoomVue = valeur;
  element("zoom-reset").textContent = Math.round(valeur) + " %";
  element("zoom-moins").disabled = valeur <= 50;
  element("zoom-plus").disabled = valeur >= 300;
}
function reglerZoom(valeur) {
  const precedent = Math.round(zoomVue);
  afficherZoom(Math.min(300, Math.max(50, valeur)));
  if (Math.round(zoomVue) !== precedent) envoyerVue("ZOOM_" + Math.round(zoomVue), "zoom");
}
element("zoom-plus").onclick = () => reglerZoom(zoomVue * 1.25);
element("zoom-moins").onclick = () => reglerZoom(zoomVue / 1.25);
element("zoom-reset").onclick = () => reglerZoom(100);
cibleVue.addEventListener("wheel", e => {
  e.preventDefault();
  const unite = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? cibleVue.clientHeight : 1;
  reglerZoom(zoomVue * Math.exp(-e.deltaY * unite * .002));
}, {passive:false});
vues.forEach(b => b.onclick = () => {
  anglesVue = [{face:180, "trois-quarts":145, profil:95, visage:180}[b.dataset.vue], b.dataset.vue==="visage" ? -3 : -12, 0];
  envoyerVue(b.dataset.vue);
});
function tournerVue(dx, dy, roulis) {
  const delta = roulis ? [0,0,dx] : [-dx,dy,0];
  anglesVue = anglesVue.map((angle,i) => (angle + delta[i]) % 360);
  envoyerVue("ORB_" + anglesVue.map(Math.round).join(","));
}
cibleVue.onpointerdown = e => {
  if (!e.isPrimary || (e.button !== 0 && e.button !== 2)) return;
  gesteVue = {id:e.pointerId,x:e.clientX,y:e.clientY,origineX:e.clientX,origineY:e.clientY,
    glisse:false,roulis:e.button===2,fil:e.button===0 ? fenetreCables.cible(e) : null};
  cibleVue.setPointerCapture(e.pointerId);
};
cibleVue.onpointermove = e => {
  if (e.pointerId !== gesteVue?.id) { if(e.pointerType==="mouse") fenetreCables.survol(e); return; }
  if(!gesteVue.glisse && Math.hypot(e.clientX-gesteVue.origineX,e.clientY-gesteVue.origineY)<4) return;
  gesteVue.glisse=true;
  tournerVue((e.clientX-gesteVue.x)*.5, (e.clientY-gesteVue.y)*.5, gesteVue.roulis || e.shiftKey);
  gesteVue.x = e.clientX; gesteVue.y = e.clientY;
};
cibleVue.onpointerup = e => {
  if(e.pointerId===gesteVue?.id && !gesteVue.glisse && gesteVue.fil &&
      Math.hypot(e.clientX-gesteVue.origineX,e.clientY-gesteVue.origineY)<4) commander("CABLE_"+gesteVue.fil);
};
cibleVue.onpointerleave = () => fenetreCables.survol(null);
cibleVue.onlostpointercapture = () => { gesteVue = null; };
cibleVue.oncontextmenu = e => e.preventDefault();
cibleVue.onkeydown = e => {
  const delta = {ArrowLeft:[-5,0],ArrowRight:[5,0],ArrowUp:[0,-5],ArrowDown:[0,5]}[e.key];
  if (delta) { e.preventDefault(); tournerVue(...delta,e.shiftKey); }
};
let capture = null, audioError = "";
function releaseAudio() {
  if (!capture) return;
  const {stream, context, node} = capture;
  capture = null;
  if (node) node.port.onmessage = null;
  stream?.getTracks().forEach(track=>track.stop());
  context?.close().catch(()=>{});
  element("audio-level").value = 0;
}
async function startAudio() {
  audioError = "";
  if (!etat.browserAudio) return commander("MICRO_ON");
  const id = crypto.randomUUID().replaceAll("-","").slice(0,16);
  const request = capture = {id};
  try {
    const device = element("audio-input").value;
    const stream = await navigator.mediaDevices.getUserMedia({video:false,audio:{
      ...(device ? {deviceId:{exact:device}} : {}), channelCount:{ideal:1}, echoCancellation:true, noiseSuppression:true}});
    if (capture !== request) {stream.getTracks().forEach(track=>track.stop()); return;}
    request.stream = stream;
    const context = request.context = new AudioContext({sampleRate:16000});
    await context.resume();
    await context.audioWorklet.addModule("/pcm.js");
    if (capture !== request) return;
    request.source = context.createMediaStreamSource(stream);
    const node = request.node = new AudioWorkletNode(context,"pcm-capture",{channelCount:1,channelCountMode:"explicit"});
    request.source.connect(node);
    node.connect(context.destination); // The worklet leaves its output silent.
    if (!await commander("MICRO_ON_" + id)) throw Error(t("Micro indisponible"));
    let tail = Promise.resolve(), pending = 0;
    node.port.onmessage = ({data}) => {
      if (capture !== request) return;
      const pcm = new Int16Array(data);
      let sum = 0;
      for (const n of pcm) sum += n*n;
      element("audio-level").value = Math.max(0, (60 + 20*Math.log10(Math.max(1,Math.sqrt(sum/pcm.length))/32768))*100/60);
      if (pending >= 5 || etat?.audioSession !== id) return;
      pending++;
      tail = tail.then(async () => {
        if (capture !== request) return;
        const r = await fetch("/audio/"+id,{method:"POST",headers:{"Content-Type":"application/octet-stream"},body:data});
        if (!r.ok && r.status !== 409 && r.status !== 429) throw Error(r.status);
      }).catch(()=>{if (capture === request) { audioError=t("Micro indisponible"); stopAudio(); }}).finally(()=>pending--);
    };
    stream.getAudioTracks()[0].addEventListener("ended",()=>{if(capture===request){audioError=t("Micro indisponible");stopAudio();}},{once:true});
    listerCameras();
  } catch (e) {
    if (capture !== request) return;
    audioError = e.name === "NotAllowedError" ? t("Autorise le microphone dans les réglages système.") : t("Micro indisponible") + " · " + e.message;
    stopAudio();
  }
}
function stopAudio() { releaseAudio(); return commander("MICRO_OFF"); }
element("micro").onclick = () => capture || etat.micro || etat.microStarting ? stopAudio() : startAudio();
element("audio-input").onchange = async () => {
  await saveChoice("audioinput");
  if(capture){await stopAudio();await startAudio();}
};
window.addEventListener("pagehide",releaseAudio);
window.addEventListener("keydown", e => {
  if (e.target.closest?.("input,textarea,select,dialog") || e.repeat || e.altKey || e.ctrlKey || e.metaKey || !["1","2","3"].includes(e.key)) return;
  const b = actions[Number(e.key)-1];
  if (!b.disabled) b.click();
});
function afficher(s) {
  if (s.lang !== activeLanguage) setLanguage(s.lang);
  if (window.reachyDesktop) element("update").textContent = t(updateLabels[updateState]);
  const dort = ["endormissement","pose sur appui","endormi"].includes(s.mode);
  if (typeof window.verifierConversation === "function") window.verifierConversation(s);
  actions[1].hidden = dort || s.mode==="réveil";
  actions[2].hidden = !actions[1].hidden;
  const emotion=emotions.find(e=>e.command===s.mode);
  element("mode").textContent = t(emotion?.label || modes[s.mode] || s.mode);
  if(emotionLang!==activeLanguage) emotionPanel();
  for(const b of element("gestes-emotion").children) b.disabled=s.mode!=="éveillé";
  emotionSound(emotion,s);
  afficherChoixCables(s);
  element("rotules").disabled = !s.rotules;
  const regard = element("iris");
  regard.disabled = !!(s.guideJR || s.electronique || s.interieur || s.cables?.length);
  if (s.iris !== undefined && document.activeElement !== regard) regard.value = String(s.iris);
  if (s.rotules) element("rotules").value = s.rotules;
  element("statut-biellettes-pollen").hidden = s.rotules !== "POLLEN";
  element("rotules-estimees").hidden = s.rotules !== "ALIEXPRESS";
  if (s.couleurs) groupesCouleurs.forEach(groupe => afficherNuancier(groupe, s));
  element("electronique").checked = !!s.electronique;
  element("interieur").checked = !!s.interieur;
  element("interieur").disabled = !!s.guideJR;
  actions[0].disabled = s.mode !== "éveillé";
  actions[1].disabled = s.mode !== "éveillé";
  actions[2].disabled = s.mode !== "endormi";
  for (const b of vues) b.setAttribute("aria-pressed", String(b.dataset.vue === s.vue));
  const micro = element("micro");
  micro.disabled = !s.microPossible;
  micro.setAttribute("aria-pressed", String(s.micro));
  if (s.erreurMicro && capture) releaseAudio();
  micro.textContent = s.micro ? t("Couper les commandes vocales") : (capture || s.microStarting) ? t("Annuler la demande") : s.microPossible ? t("Commandes vocales hors ligne") : t("Micro indisponible");
  element("audio-level").hidden = !capture?.stream;
  const aide = audioError || (s.erreurMicro && (t("Vérifie le micro et ses autorisations.") + " " + s.erreurMicro)) || (s.micro ? t("Dis « dis oui », « fais dodo » ou « réveille-toi ».") :
    s.microPossible ? "" : t("Sur ce système, utilise les boutons ou les touches 1, 2 et 3."));
  element("aide-micro").textContent = aide;
  element("aide-micro").hidden = !aide;
  element("moteur").textContent = "MuJoCo "+s.version;
}
async function actualiser() {
  try {
    const r = await fetch("/etat");
    if (!r.ok) throw Error();
    const prochain = await r.json();
    if ((!etat || etat.guideJR !== prochain.guideJR || etat.vue !== prochain.vue) && !gesteVue && Array.isArray(prochain.anglesVue)) anglesVue = [...prochain.anglesVue];
    if ((!etat || etat.guideJR !== prochain.guideJR) && Number.isFinite(prochain.zoom)) afficherZoom(prochain.zoom);
    const teintesChangees = prochain.couleurs && Object.keys(prochain.couleurs).some(zone =>
      prochain.couleurs[zone] !== etat?.couleurs?.[zone]);
    etat = prochain;
    if (teintesChangees) document.dispatchEvent(new Event("atelier-filaments"));
    afficher(etat);
    if (!enLigne) incident("");
    element("connexion").textContent = t("Simulation locale");
    element("led").className = "ok";
    enLigne = true;
  } catch {
    enLigne = false;
    element("connexion").textContent = t("Déconnecté");
    element("led").className = "";
    actions.forEach(b => b.disabled = true);
    element("micro").disabled = true;
    incident(t("Connexion perdue. Relance l’Atelier Reachy pour reprendre."));
  }
  setTimeout(actualiser, document.hidden ? 1200 : 240);
}
async function scene() {
  try {
    if (!document.hidden && element("pieces").hidden) {
      const r = await fetch("/vue-3d");
      if (r.ok) await fenetreCables.afficher(await r.arrayBuffer());
    }
  } catch {
    // L'indicateur de connexion est géré par la requête de télémétrie.
  } finally { setTimeout(scene, !enLigne || document.hidden ? 800 : 75); }
}
const updateLabels = {update:"Mises à jour", checking:"Recherche…", upToDate:"À jour", downloading:"Téléchargement…",
  installing:"Redémarrage…", updateError:"Mise à jour indisponible"};
let updateState = "update";
if (window.reachyDesktop) {
  element("ouvrir-stl").hidden = false;
  element("ouvrir-stl").onclick = () => window.reachyDesktop.openPrintFiles();
  element("update").hidden = false;
  element("update").onclick = () => window.reachyDesktop.update();
  window.reachyDesktop.onStatus(key => {if (updateLabels[key]) updateState = key;});
}
element("language").onchange = e => commander("LANG_" + e.target.value);
let resizeTimer, lastSize;
const scenePanel = document.querySelector(".scene");
new ResizeObserver(() => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(async () => {
    const {width:w, height:h} = scenePanel.getBoundingClientRect();
    if (w < 1 || h < 1) return;
    const scale = Math.min(Math.max(1.3,devicePixelRatio),2048/w,1440/h,Math.sqrt(2350000/(w*h)));
    const dim = n => Math.max(128, Math.floor(n*scale/8)*8);
    const size = dim(w)+"x"+dim(h);
    if (size !== lastSize && await commander("VIEW_"+size)) lastSize = size;
  }, 350);
}).observe(scenePanel);
actualiser(); scene();

const webcam = element("webcam"), video = element("video"), messageCamera = element("aide-camera");
const cameraInput = element("camera-input");
const cameraChoices = element("camera-choices"), useCamera = element("use-camera");
const selectors = {videoinput:cameraInput, audioinput:element("audio-input"), audiooutput:element("audio-output")};
const deviceTitles = {videoinput:"Caméra", audioinput:"Microphone", audiooutput:"Sortie son"};
const storageKey = "reachy-device-preferences";
let preferences = {};
const preferencesReady = (async () => {
  try {
    preferences = (window.reachyDesktop?.devices ? await window.reachyDesktop.devices() :
      JSON.parse(localStorage.getItem(storageKey) || "{}")) || {};
  } catch { incident(t("Choix non enregistré")); }
})();
async function saveChoice(kind) {
  const select = selectors[kind], option = select.selectedOptions[0];
  if (!option || option.disabled) return;
  const device = {id:option.value, label:option.dataset.label || ""};
  preferences[kind] = device;
  try {
    if (window.reachyDesktop?.saveDevice) await window.reachyDesktop.saveDevice(kind,device);
    else localStorage.setItem(storageKey,JSON.stringify(preferences));
  } catch { incident(t("Choix non enregistré")); }
}
element("audio-output").onchange = async () => {
  await saveChoice("audiooutput");
  if(activeSound && !activeSound.paused) {
    try {await activeSound.setSinkId(selectors.audiooutput.value);}
    catch(e){activeSound.pause();incident(t("Sortie son")+" · "+e.message);}
  }
};
element("test-output").onclick = async () => {
  const button = element("test-output"), context = new AudioContext();
  button.disabled = true;
  try {
    const sink = selectors.audiooutput.value;
    if (sink) await context.setSinkId(sink);
    await context.resume();
    const tone = context.createOscillator(), gain = context.createGain();
    const now = context.currentTime;
    tone.frequency.value = 523.25;
    gain.gain.setValueAtTime(0, now);
    gain.gain.linearRampToValueAtTime(.09, now+.025);
    gain.gain.linearRampToValueAtTime(0, now+.4);
    tone.connect(gain).connect(context.destination);
    await new Promise(resolve => {tone.onended=resolve; tone.start(now); tone.stop(now+.42);});
  } catch(e) { incident(t("Sortie son")+" · "+e.message); }
  finally {await context.close(); button.disabled=false;}
};
let fluxCamera = null, demandeCamera = 0, enAttente = false;
let cameraListRequest = 0;
async function listerCameras() {
  const version = ++cameraListRequest;
  if (!navigator.mediaDevices?.enumerateDevices) return;
  try {
    await preferencesReady;
    const all = await navigator.mediaDevices.enumerateDevices();
    if (version !== cameraListRequest) return;
    for (const [kind,select] of Object.entries(selectors)) {
      const devices = all.filter(d=>d.kind===kind && d.deviceId && d.deviceId!=="default" && d.deviceId!=="communications");
      const saved = preferences[kind], sameName = devices.filter(d=>saved?.label && d.label===saved.label);
      const selected = devices.find(d=>d.deviceId===saved?.id) || (sameName.length===1 && sameName[0]);
      select.replaceChildren(new Option(t("Par défaut"), ""), ...devices.map((d,i)=>{
        const o=new Option(d.label || t(deviceTitles[kind])+" "+(i+1),d.deviceId);
        o.dataset.label=d.label;
        return o;
      }));
      if (selected) select.value=selected.deviceId;
      else if(saved?.id){
        const missing=new Option((saved.label || t(deviceTitles[kind]))+" · "+t("Indisponible"),saved.id);
        missing.disabled=true; select.add(missing); select.value=missing.value;
      }
    }
  } catch { /* The system default remains usable before device permission. */ }
}
navigator.mediaDevices?.addEventListener("devicechange", listerCameras);
listerCameras();
function arreterCamera() {
  demandeCamera++;
  oublierVisage();
  enAttente = false;
  if (fluxCamera) fluxCamera.getTracks().forEach(piste => piste.stop());
  video.srcObject = fluxCamera = null;
  reglerVision();
  element("retour-camera").hidden = true;
  webcam.setAttribute("aria-pressed", "false");
  webcam.textContent = t("Activer la caméra");
  cameraChoices.hidden = true;
  webcam.setAttribute("aria-expanded","false");
  useCamera.hidden = false;
  messageCamera.hidden = true;
}
async function demarrerCamera() {
  const demande = ++demandeCamera;
  enAttente = true;
  cameraChoices.hidden = false;
  webcam.setAttribute("aria-expanded","true");
  useCamera.hidden = true;
  webcam.textContent = t("Annuler la demande");
  messageCamera.hidden = true;
  try {
    if (!navigator.mediaDevices?.getUserMedia) throw new Error("indisponible");
    const constraints = {width:{ideal:640}, height:{ideal:480}};
    if (cameraInput.value) constraints.deviceId = {exact:cameraInput.value};
    const flux = await navigator.mediaDevices.getUserMedia({video:constraints, audio:false});
    if (demande !== demandeCamera) { flux.getTracks().forEach(p => p.stop()); return; }
    fluxCamera = flux;
    video.srcObject = flux;
    await video.play();
    if (demande !== demandeCamera) return;
    flux.getVideoTracks()[0].addEventListener("ended", () => {if (demande === demandeCamera) arreterCamera();}, {once:true});
    enAttente = false;
    element("retour-camera").hidden = false;
    reglerVision();
    webcam.setAttribute("aria-pressed", "true");
    webcam.textContent = t("Couper la caméra");
    listerCameras();
    analyserCamera(demande);
  } catch (e) {
    if (demande !== demandeCamera) return;
    arreterCamera();
    cameraChoices.hidden = false;
    webcam.setAttribute("aria-expanded","true");
    webcam.textContent = t("Annuler la demande");
    messageCamera.textContent = e.name === "NotAllowedError" ? t("Caméra refusée. Tu peux autoriser la caméra dans les réglages du site.") :
      e.name === "NotFoundError" ? t("Aucune webcam détectée sur cet ordinateur.") :
      e.name === "NotReadableError" ? t("Caméra occupée ou inaccessible. Choisis une autre caméra.") :
      t("Caméra indisponible. Vérifie le branchement et les autorisations du navigateur.");
    messageCamera.hidden = false;
  }
}
webcam.onclick = async () => {
  if (!cameraChoices.hidden) { arreterCamera(); return; }
  cameraChoices.hidden = false;
  webcam.setAttribute("aria-expanded","true");
  webcam.textContent = t("Annuler la demande");
  await listerCameras();
  if (!cameraChoices.hidden) cameraInput.focus();
};
useCamera.onclick = demarrerCamera;
cameraInput.onchange = async () => {
  const switchLive = Boolean(fluxCamera || enAttente);
  if (switchLive) arreterCamera();
  await saveChoice("videoinput");
  if (switchLive) demarrerCamera();
};
window.addEventListener("pagehide", arreterCamera);

const suivi = element("suivre"), indication = element("etat-suivi");
const analyse = document.createElement("canvas");
const pixelsCamera = analyse.getContext("2d", {willReadFrequently:true});
let modeleVisage, dernierCentre = null;
function chargerDetecteur() {
  if (!modeleVisage) {
    modeleVisage = fetch("/facefinder").then(async r => {
      if (!r.ok) throw Error("Modèle indisponible");
      return pico.unpack_cascade(new Int8Array(await r.arrayBuffer()));
    }).catch(e => { modeleVisage = null; throw e; });
  }
  return modeleVisage;
}
async function envoyerVisage(position, generation) {
  if (!Number.isInteger(generation)) return;
  const rep = await fetch("/visage", {method:"POST", headers:{"Content-Type":"application/json"},
    body:JSON.stringify({generation, position})});
  if (!rep.ok) throw Error(t("Suivi indisponible"));
}
function oublierVisage() {
  dernierCentre = null;
  if (fluxCamera && enLigne) envoyerVisage(null, etat.suiviGeneration).catch(() => {});
}
suivi.onchange = oublierVisage;
function centreDuVisage(classer) {
  const largeur = 320, hauteur = Math.max(1, Math.round(largeur * video.videoHeight / video.videoWidth));
  if (analyse.width !== largeur || analyse.height !== hauteur) {
    analyse.width = largeur; analyse.height = hauteur;
  }
  pixelsCamera.drawImage(video, 0, 0, largeur, hauteur);
  const rgba = pixelsCamera.getImageData(0, 0, largeur, hauteur).data;
  const gris = new Uint8Array(largeur * hauteur);
  for (let i=0, j=0; i<gris.length; ++i, j+=4) gris[i] = (2*rgba[j] + 7*rgba[j+1] + rgba[j+2])/10;
  const detections = pico.run_cascade({pixels:gris, nrows:hauteur, ncols:largeur, ldim:largeur}, classer,
    {shiftfactor:.1, minsize:28, maxsize:Math.min(largeur, hauteur), scalefactor:1.12});
  const visages = pico.cluster_detections(detections, .25).filter(d => d[3] >= 8);
  if (!visages.length) return null;
  visages.sort((a,b) => b[2]-a[2]);
  // Garder le même visage entre deux images si quelqu’un d’autre entre dans le cadre.
  const proche = dernierCentre && visages.find(d =>
    Math.hypot(d[1]-(dernierCentre[0]+1)*largeur/2, d[0]-(dernierCentre[1]+1)*hauteur/2) < d[2]*.55);
  const [y, x] = proche || visages[0];
  return [2*x/largeur-1, 2*y/hauteur-1];
}
async function analyserCamera(session) {
  if (session !== demandeCamera || !fluxCamera) return;
  const generation = etat?.suiviGeneration;
  const disponible = () => session === demandeCamera && fluxCamera && suivi.checked && !document.hidden &&
    enLigne && etat?.mode === "éveillé" && generation === etat.suiviGeneration;
  let delai = 140;
  try {
    if (disponible() && video.readyState >= 2) {
      const classer = await chargerDetecteur();
      if (disponible()) {
        dernierCentre = centreDuVisage(classer);
        await envoyerVisage(dernierCentre, generation);
        if (disponible()) indication.textContent = dernierCentre ? t("Je te vois !") : t("Je cherche ton visage");
      }
    } else {
      dernierCentre = null;
      indication.textContent = !suivi.checked ? t("Suivi désactivé") : t("Suivi en pause");
    }
  } catch {
    indication.textContent = t("Suivi indisponible");
    delai = 1500;
  } finally {
    if (session === demandeCamera && fluxCamera) setTimeout(() => analyserCamera(session), delai);
  }
}
