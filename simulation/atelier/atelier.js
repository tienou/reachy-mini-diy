"use strict";
const element = id => document.getElementById(id);
let etat, enLigne = false;
const modes = {"éveillé":"Éveillé", hochement:"Il dit oui", endormissement:"Il s’endort", "pose sur appui":"Il se pose", endormi:"Il dort", réveil:"Il se réveille"};
const actions = [...document.querySelectorAll("[data-act]")];
const vues = [...document.querySelectorAll("[data-vue]")];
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
  } catch { incident(t("Commande non reçue. Vérifie que le simulateur est ouvert.")); }
}
actions.forEach(b => b.onclick = () => commander(b.dataset.act));
vues.forEach(b => b.onclick = () => commander(b.dataset.vue));
element("micro").onclick = () => commander(etat.micro ? "MICRO_OFF" : "MICRO_ON");
window.addEventListener("keydown", e => {
  if (e.repeat || e.altKey || e.ctrlKey || e.metaKey || !["1","2","3"].includes(e.key)) return;
  const b = actions[Number(e.key)-1];
  if (!b.disabled) b.click();
});
const decimal = n => n.toLocaleString(activeLanguage, {maximumFractionDigits:3});
function afficher(s) {
  if (s.lang !== activeLanguage) setLanguage(s.lang);
  if (window.reachyDesktop) element("update").textContent = t(updateLabels[updateState]);
  const dort = ["endormissement","pose sur appui","endormi"].includes(s.mode);
  element("mode").textContent = t(modes[s.mode]);
  actions[0].disabled = s.mode !== "éveillé";
  actions[1].disabled = dort;
  actions[2].disabled = !dort;
  for (const b of vues) b.setAttribute("aria-pressed", String(b.dataset.vue === s.vue));
  const micro = element("micro");
  micro.disabled = !s.microPossible;
  micro.setAttribute("aria-pressed", String(s.micro));
  micro.textContent = s.micro ? t("Couper le micro") : s.microPossible ? t("Activer le micro") : t("Micro indisponible");
  const aide = (s.erreurMicro && t("Vérifie le micro et ses autorisations.")) || (s.micro ? t("Dis « dis oui », « fais dodo » ou « réveille-toi ».") :
    s.microPossible ? "" : t("Sur ce système, utilise les boutons ou les touches 1, 2 et 3."));
  element("aide-micro").textContent = aide;
  element("aide-micro").hidden = !aide;
  element("pitch").textContent = decimal(s.pose[0])+"°";
  element("axes").textContent = s.pose.slice(1).map(n=>decimal(n)+"°").join(" / ");
  element("appuis").textContent = s.contacts+" / 4";
  element("servos").textContent = s.actifs+" / 9";
  element("couple").textContent = decimal(s.couple)+" N·m";
  element("moteur").textContent = "MuJoCo "+s.version;
}
async function actualiser() {
  try {
    const r = await fetch("/etat");
    if (!r.ok) throw Error();
    etat = await r.json();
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
    if (!document.hidden) {
      const r = await fetch("/scene.jpg");
      if (r.ok) {
        const url = URL.createObjectURL(await r.blob()), robot = element("robot"), ancien = robot.src;
        robot.src = url;
        robot.hidden = false;
        if (ancien.startsWith("blob:")) URL.revokeObjectURL(ancien);
      }
    }
  } catch {
    // L'indicateur de connexion est géré par la requête de télémétrie.
  } finally { setTimeout(scene, !enLigne || document.hidden ? 800 : 75); }
}
const updateLabels = {update:"Mises à jour", checking:"Recherche…", upToDate:"À jour", downloading:"Téléchargement…",
  installUpdate:"Installer la mise à jour", updateError:"Mise à jour indisponible"};
let updateState = "update";
if (window.reachyDesktop) {
  element("update").hidden = false;
  element("update").onclick = () => window.reachyDesktop.update();
  window.reachyDesktop.onStatus(key => {if (updateLabels[key]) updateState = key;});
}
element("language").onchange = e => commander("LANG_" + e.target.value);
actualiser(); scene();

const webcam = element("webcam"), video = element("video"), messageCamera = element("aide-camera");
let fluxCamera = null, demandeCamera = 0, enAttente = false;
function arreterCamera() {
  demandeCamera++;
  oublierVisage();
  enAttente = false;
  if (fluxCamera) fluxCamera.getTracks().forEach(piste => piste.stop());
  video.srcObject = fluxCamera = null;
  element("retour-camera").hidden = true;
  webcam.setAttribute("aria-pressed", "false");
  webcam.textContent = t("Activer la caméra");
  messageCamera.hidden = true;
}
webcam.onclick = async () => {
  if (fluxCamera || enAttente) { arreterCamera(); return; }
  const demande = ++demandeCamera;
  enAttente = true;
  webcam.textContent = t("Annuler la demande");
  messageCamera.hidden = true;
  try {
    if (!navigator.mediaDevices?.getUserMedia) throw new Error("indisponible");
    const flux = await navigator.mediaDevices.getUserMedia({video:{width:{ideal:640}, height:{ideal:480}}, audio:false});
    if (demande !== demandeCamera) { flux.getTracks().forEach(p => p.stop()); return; }
    fluxCamera = flux;
    video.srcObject = flux;
    await video.play();
    if (demande !== demandeCamera) return;
    flux.getVideoTracks()[0].addEventListener("ended", arreterCamera, {once:true});
    enAttente = false;
    element("retour-camera").hidden = false;
    webcam.setAttribute("aria-pressed", "true");
    webcam.textContent = t("Couper la caméra");
    analyserCamera(demande);
  } catch (e) {
    if (demande !== demandeCamera) return;
    arreterCamera();
    messageCamera.textContent = e.name === "NotAllowedError" ? t("Caméra refusée. Tu peux autoriser la caméra dans les réglages du site.") :
      e.name === "NotFoundError" ? t("Aucune webcam détectée sur cet ordinateur.") :
      t("Caméra indisponible. Vérifie le branchement et les autorisations du navigateur.");
    messageCamera.hidden = false;
  }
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
