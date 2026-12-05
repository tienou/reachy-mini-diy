"use strict";
const languageCodes = ["fr", "en", "de", "es", "it", "pt", "nl"];
const messages = {"Atelier Reachy":["Reachy Workshop","Reachy-Werkstatt","Taller Reachy","Laboratorio Reachy","Oficina Reachy","Reachy-werkplaats"],
"Émotions":["Emotions","Gefühle","Emociones","Emozioni","Emoções","Emoties"],
"Glisse pour tourner · Maj + glisser pour le roulis":["Drag to rotate · Shift + drag to roll","Ziehen zum Drehen · Umschalt + Ziehen zum Rollen","Arrastra para girar · Mayús + arrastrar para inclinar","Trascina per ruotare · Maiusc + trascina per il rollio","Arrasta para rodar · Shift + arrastar para inclinar","Sleep om te draaien · Shift + slepen om te kantelen"],
"Dézoomer":["Zoom out","Verkleinern","Alejar","Riduci zoom","Diminuir zoom","Uitzoomen"],
"Zoomer":["Zoom in","Vergrößern","Acercar","Aumenta zoom","Aumentar zoom","Inzoomen"],
"Rétablir le zoom à 100 %":["Reset zoom to 100%","Zoom auf 100 % zurücksetzen","Restablecer el zoom al 100 %","Ripristina zoom al 100%","Repor zoom a 100%","Zoom terugzetten naar 100%"],
"Joie":["Joy","Freude","Alegría","Gioia","Alegria","Vreugde"],
"Fou rire":["Giggles","Lachanfall","Carcajada","Risata","Gargalhada","Slappe lach"],
"Fierté":["Pride","Stolz","Orgullo","Orgoglio","Orgulho","Trots"],
"Curiosité":["Curiosity","Neugier","Curiosidad","Curiosità","Curiosidade","Nieuwsgierigheid"],
"Anticipation":["Anticipation","Erwartung","Expectación","Attesa","Expectativa","Verwachting"],
"Impatience":["Impatience","Ungeduld","Impaciencia","Impazienza","Impaciência","Ongeduld"],
"À l’écoute":["Listening","Aufmerksam","Escuchando","In ascolto","A escutar","Luisteren"],
"Confiance":["Trust","Vertrauen","Confianza","Fiducia","Confiança","Vertrouwen"],
"Sérénité":["Serenity","Gelassenheit","Serenidad","Serenità","Serenidade","Kalmte"],
"Affection":["Affection","Zuneigung","Cariño","Affetto","Carinho","Genegenheid"],
"Surprise":["Surprise","Überraschung","Sorpresa","Sorpresa","Surpresa","Verrassing"],
"Émerveillement":["Amazement","Staunen","Asombro","Meraviglia","Admiração","Verwondering"],
"Oups !":["Oops!","Hoppla!","¡Uy!","Ops!","Ops!","Oeps!"],
"Peur":["Fear","Angst","Miedo","Paura","Medo","Angst"],
"Timidité":["Shyness","Schüchternheit","Timidez","Timidezza","Timidez","Verlegenheid"],
"Tristesse":["Sadness","Trauer","Tristeza","Tristezza","Tristeza","Verdriet"],
"Solitude":["Loneliness","Einsamkeit","Soledad","Solitudine","Solidão","Eenzaamheid"],
"Colère":["Anger","Wut","Ira","Rabbia","Raiva","Woede"],
"Frustration":["Frustration","Frust","Frustración","Frustrazione","Frustração","Frustratie"],
"Dégoût":["Disgust","Ekel","Asco","Disgusto","Nojo","Afkeer"],
"Mécontent":["Displeased","Verärgert","Descontento","Scontento","Descontente","Misnoegd"],
"Coucou !":["Peekaboo!","Kuckuck!","¡Cucú!","Cucù!","Cuco!","Kiekeboe!"],
"Réflexion":["Thinking","Nachdenken","Reflexión","Riflessione","Reflexão","Nadenken"],
"Caméra":["Camera","Kamera","Cámara","Fotocamera","Câmara","Camera"],
"Utiliser cette caméra":["Use this camera","Diese Kamera verwenden","Usar esta cámara","Usa questa videocamera","Usar esta câmara","Deze camera gebruiken"],
"Sortie son":["Audio output","Audioausgabe","Salida de audio","Uscita audio","Saída de áudio","Audio-uitgang"],
"Tester le son":["Test sound","Ton testen","Probar sonido","Prova audio","Testar o som","Geluid testen"],
"Choix non enregistré":["Preference not saved","Auswahl nicht gespeichert","Selección no guardada","Scelta non salvata","Escolha não guardada","Keuze niet opgeslagen"],
"Indisponible":["Unavailable","Nicht verfügbar","No disponible","Non disponibile","Indisponível","Niet beschikbaar"],
"Caméra occupée ou inaccessible. Choisis une autre caméra.":["Camera busy or unavailable. Choose another camera.","Kamera belegt oder nicht erreichbar. Wähle eine andere Kamera.","Cámara ocupada o inaccesible. Elige otra cámara.","Videocamera occupata o inaccessibile. Scegline un’altra.","Câmara ocupada ou inacessível. Escolhe outra câmara.","Camera bezet of niet bereikbaar. Kies een andere camera."],
"Microphone":["Microphone","Mikrofon","Micrófono","Microfono","Microfone","Microfoon"],
"Niveau du micro":["Microphone level","Mikrofonpegel","Nivel del micrófono","Livello del microfono","Nível do microfone","Microfoonniveau"],
"Par défaut":["System default","Systemstandard","Predeterminado","Predefinito","Predefinido","Systeemstandaard"],
"Autorise le microphone dans les réglages système.":["Allow microphone access in system settings.","Erlaube den Mikrofonzugriff in den Systemeinstellungen.","Permite el acceso al micrófono en los ajustes del sistema.","Consenti l’accesso al microfono nelle impostazioni di sistema.","Permite o acesso ao microfone nas definições do sistema.","Geef toegang tot de microfoon in de systeeminstellingen."],
"Connexion…":["Connecting…","Verbinden…","Conectando…","Connessione…","A ligar…","Verbinden…"],
"Simulation 3D":["3D simulation","3D-Simulation","Simulación 3D","Simulazione 3D","Simulação 3D","3D-simulatie"],
"Reachy dans le simulateur 3D":["Reachy in the 3D simulator","Reachy im 3D-Simulator","Reachy en el simulador 3D","Reachy nel simulatore 3D","Reachy no simulador 3D","Reachy in de 3D-simulator"],
"VUE 3D":["3D VIEW","3D-ANSICHT","VISTA 3D","VISTA 3D","VISTA 3D","3D-BEELD"],
"Chargement…":["Loading…","Wird geladen…","Cargando…","Caricamento…","A carregar…","Laden…"],
"Retour en direct de ta webcam":["Live webcam preview","Livebild deiner Webcam","Vista en directo de tu cámara","Anteprima della webcam","Pré-visualização da câmara","Livebeeld van je webcam"],
"Suivre mon visage":["Follow my face","Meinem Gesicht folgen","Sigue mi cara","Segui il mio viso","Seguir o meu rosto","Volg mijn gezicht"],
"Point de vue":["Viewpoint","Blickwinkel","Punto de vista","Punto di vista","Ponto de vista","Standpunt"],
"Face":["Front","Vorne","Frente","Davanti","Frente","Voorkant"],
"Trois-quarts":["Three-quarter","Schräg","Tres cuartos","Tre quarti","Três quartos","Schuin"],
"Profil":["Side","Seite","Perfil","Profilo","Perfil","Zijkant"],
"Commandes de Reachy":["Reachy controls","Reachys Steuerung","Controles de Reachy","Comandi di Reachy","Controlos do Reachy","Bediening van Reachy"],
"À toi de jouer":["Your turn","Du bist dran","Te toca","Tocca a te","É a tua vez","Jij bent aan de beurt"],
"Dis oui":["Say yes","Sag ja","Di que sí","Di sì","Diz sim","Zeg ja"],
"Hoche la tête":["Nod","Mit dem Kopf nicken","Asiente","Annuisci","Acenar com a cabeça","Knikken"],
"Fais dodo":["Go to sleep","Geh schlafen","A dormir","Fai la nanna","Vai dormir","Ga slapen"],
"Pose la tête":["Rest your head","Kopf ablegen","Apoya la cabeza","Appoggia la testa","Pousar a cabeça","Laat je hoofd rusten"],
"Réveille-toi":["Wake up","Wach auf","Despierta","Svegliati","Acorda","Word wakker"],
"Relève la tête":["Lift your head","Kopf heben","Levanta la cabeza","Alza la testa","Levantar a cabeça","Til je hoofd op"],
"Activer la caméra":["Turn camera on","Kamera einschalten","Activar cámara","Attiva fotocamera","Ligar câmara","Camera aan"],
"Activer le micro":["Turn mic on","Mikrofon einschalten","Activar micrófono","Attiva microfono","Ligar microfone","Microfoon aan"],
"Tableau technique":["Telemetry","Messwerte","Telemetría","Telemetria","Telemetria","Meetwaarden"],
"Tangage":["Pitch","Nicken","Cabeceo","Beccheggio","Inclinação","Knikhoek"],
"Roulis / lacet":["Roll / yaw","Rollen / Gieren","Alabeo / guiñada","Rollio / imbardata","Rolagem / guinada","Rol / gierhoek"],
"Charge sur le bord du corps":["Body rim load","Last am Gehäuserand","Carga sobre el borde del cuerpo","Carico sul bordo del corpo","Carga no bordo do corpo","Belasting op de romprand"],
"Servos actifs":["Active servos","Aktive Servos","Servos activos","Servi attivi","Servos ativos","Actieve servo’s"],
"Couple maximal instantané":["Peak torque now","Aktuelles Spitzendrehmoment","Par máximo actual","Coppia massima istantanea","Binário máximo atual","Huidig piekkoppel"],
"Éveillé":["Awake","Wach","Despierto","Sveglio","Acordado","Wakker"],
"Il dit oui":["Nodding","Nickt","Asintiendo","Annuisce","A acenar","Knikt"],
"Il s’endort":["Falling asleep","Schläft ein","Se está durmiendo","Si addormenta","A adormecer","Valt in slaap"],
"Il se pose":["Settling down","Legt den Kopf ab","Se acomoda","Si appoggia","A pousar a cabeça","Laat zijn hoofd rusten"],
"Il dort":["Asleep","Schläft","Dormido","Dorme","A dormir","Slaapt"],
"Il se réveille":["Waking up","Wacht auf","Se está despertando","Si sveglia","A acordar","Wordt wakker"],
"Couper le micro":["Turn mic off","Mikrofon ausschalten","Desactivar micrófono","Disattiva microfono","Desligar microfone","Microfoon uit"],
"Micro indisponible":["Mic unavailable","Kein Mikrofon verfügbar","Micrófono no disponible","Microfono non disponibile","Microfone indisponível","Microfoon niet beschikbaar"],
"Dis « dis oui », « fais dodo » ou « réveille-toi ».":["Say “say yes”, “go to sleep” or “wake up”.","Sag „sag ja“, „geh schlafen“ oder „wach auf“.","Di «di que sí», «a dormir» o «despierta».","Di’ «di sì», «fai la nanna» o «svegliati».","Diz «diz sim», «vai dormir» ou «acorda».","Zeg ‘zeg ja’, ‘ga slapen’ of ‘word wakker’."],
"Sur ce système, utilise les boutons ou les touches 1, 2 et 3.":["Use the buttons or keys 1, 2 and 3.","Benutze die Tasten 1, 2 und 3 oder die Schaltflächen.","Usa los botones o las teclas 1, 2 y 3.","Usa i pulsanti o i tasti 1, 2 e 3.","Usa os botões ou as teclas 1, 2 e 3.","Gebruik de knoppen of toetsen 1, 2 en 3."],
"Simulation locale":["Local simulation","Lokale Simulation","Simulación local","Simulazione locale","Simulação local","Lokale simulatie"],
"Déconnecté":["Disconnected","Getrennt","Desconectado","Disconnesso","Desligado","Verbinding verbroken"],
"Commande non reçue. Vérifie que le simulateur est ouvert.":["Command failed. Check that the simulator is open.","Befehl fehlgeschlagen. Prüfe, ob der Simulator geöffnet ist.","No se recibió la orden. Comprueba el simulador.","Comando non ricevuto. Controlla il simulatore.","Comando não recebido. Verifica o simulador.","Opdracht mislukt. Controleer of de simulator open is."],
"Connexion perdue. Relance l’Atelier Reachy pour reprendre.":["Connection lost. Restart Reachy Workshop.","Verbindung verloren. Starte die Werkstatt neu.","Conexión perdida. Reinicia el taller.","Connessione persa. Riavvia il laboratorio.","Ligação perdida. Reinicia a oficina.","Verbinding verbroken. Start de werkplaats opnieuw."],
"Annuler la demande":["Cancel request","Anfrage abbrechen","Cancelar solicitud","Annulla richiesta","Cancelar pedido","Aanvraag annuleren"],
"Couper la caméra":["Turn camera off","Kamera ausschalten","Desactivar cámara","Disattiva fotocamera","Desligar câmara","Camera uit"],
"Caméra refusée. Tu peux autoriser la caméra dans les réglages du site.":["Camera access denied. Check your camera permissions.","Kamerazugriff verweigert. Prüfe die Berechtigungen.","Acceso denegado. Revisa los permisos de cámara.","Accesso negato. Controlla i permessi della fotocamera.","Acesso negado. Verifica as permissões da câmara.","Geen cameratoegang. Controleer de machtigingen."],
"Aucune webcam détectée sur cet ordinateur.":["No webcam detected.","Keine Webcam gefunden.","No se ha detectado ninguna cámara.","Nessuna webcam rilevata.","Nenhuma câmara detetada.","Geen webcam gevonden."],
"Caméra indisponible. Vérifie le branchement et les autorisations du navigateur.":["Camera unavailable. Check the connection and permissions.","Kamera nicht verfügbar. Prüfe Anschluss und Berechtigungen.","Cámara no disponible. Revisa la conexión y los permisos.","Fotocamera non disponibile. Controlla collegamento e permessi.","Câmara indisponível. Verifica a ligação e as permissões.","Camera niet beschikbaar. Controleer de aansluiting en machtigingen."],
"Je te vois !":["I see you!","Ich sehe dich!","¡Te veo!","Ti vedo!","Estou a ver-te!","Ik zie je!"],
"Je cherche ton visage":["Looking for your face","Ich suche dein Gesicht","Buscando tu cara","Cerco il tuo viso","À procura do teu rosto","Ik zoek je gezicht"],
"Suivi désactivé":["Tracking off","Verfolgung aus","Seguimiento desactivado","Inseguimento disattivato","Seguimento desligado","Volgen uit"],
"Suivi en pause":["Tracking paused","Verfolgung pausiert","Seguimiento en pausa","Inseguimento in pausa","Seguimento em pausa","Volgen gepauzeerd"],
"Suivi indisponible":["Tracking unavailable","Verfolgung nicht verfügbar","Seguimiento no disponible","Inseguimento non disponibile","Seguimento indisponível","Volgen niet beschikbaar"],
"Langue":["Language","Sprache","Idioma","Lingua","Idioma","Taal"],
"Mises à jour":["Check for updates","Updates suchen","Buscar actualizaciones","Cerca aggiornamenti","Procurar atualizações","Zoek updates"],
"Recherche…":["Checking…","Suche…","Buscando…","Ricerca…","A procurar…","Zoeken…"],
"À jour":["Up to date","Aktuell","Actualizado","Aggiornato","Atualizado","Bijgewerkt"],
"Téléchargement…":["Downloading…","Wird heruntergeladen…","Descargando…","Download…","A transferir…","Downloaden…"],
"Redémarrage…":["Restarting…","Neustart…","Reiniciando…","Riavvio…","A reiniciar…","Opnieuw starten…"],
"Installer la mise à jour":["Install update","Update installieren","Instalar actualización","Installa aggiornamento","Instalar atualização","Update installeren"],
"Mise à jour indisponible":["Update unavailable","Update nicht verfügbar","Actualización no disponible","Aggiornamento non disponibile","Atualização indisponível","Update niet beschikbaar"],
"Vérifie le micro et ses autorisations.":["Check your microphone and permissions.","Prüfe Mikrofon und Berechtigungen.","Comprueba el micrófono y sus permisos.","Controlla microfono e permessi.","Verifica o microfone e as permissões.","Controleer je microfoon en machtigingen."]};
let activeLanguage = "fr";
const t = key => messages[key]?.[languageCodes.indexOf(activeLanguage)-1] || key;
const staticText = [];
const tree = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
while (tree.nextNode()) {
  const node = tree.currentNode, key = node.nodeValue.trim();
  if (messages[key]) staticText.push([node, key]);
}
const attributes = [];
for (const el of document.querySelectorAll("[aria-label],[alt]"))
  for (const attr of ["aria-label","alt"])
    if(el.hasAttribute(attr)) attributes.push([el,attr,el.getAttribute(attr)]);
function setLanguage(lang) {
  if (!languageCodes.includes(lang)) return;
  activeLanguage = lang;
  document.documentElement.lang = lang;
  document.title = t("Atelier Reachy");
  for (const [node,key] of staticText) node.nodeValue = t(key);
  for (const [el,attr,key] of attributes) el.setAttribute(attr,t(key));
  document.querySelector("#language").value = lang;
}
