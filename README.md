# Reachy Mini DIY · Atelier Reachy

Atelier familial indépendant dérivé du Reachy Mini de Pollen Robotics et de l’adaptation de Varshil Gandhi. Simulateur MuJoCo d’un robot à biellettes de 105 mm, neuf servos, webcam et commandes vocales locales.

[Montage des antennes sur les moyeux Pollen](docs/antennes-pollen.md) · [Rendu des yeux de Varshil](docs/yeux-varshil.md)

L’[étude de la prochaine mécanique sur la CAO Pollen](pollen-diy/README.md) comprend une maquette séparée, les logements des capteurs et les mesures en dodo avec les MG90S.

## Installer

Télécharger la [version bêta depuis les releases](https://github.com/tienou/reachy-mini-diy/releases). La bêta 16 fournit l’installateur **Windows x64**. Pour Linux x86-64 et macOS (Apple Silicon ou Intel), choisir la [bêta 7](https://github.com/tienou/reachy-mini-diy/releases/tag/v0.1.0-beta.7). Sous Linux, autoriser l’exécution du fichier dans ses propriétés. Une session graphique avec OpenGL est nécessaire. Selon la distribution, AppImage peut nécessiter FUSE 2 ; l’option `--appimage-extract-and-run` permet aussi l’extraction. Sous Windows, l’installateur de cette première version est distribué sans certificat de signature commerciale.

Les éditions de bureau embarquent le moteur, une fenêtre dédiée et sept petits modèles de voix : français, anglais, allemand, espagnol, italien, portugais et néerlandais. Choisir la langue puis activer le micro. Les exemples de commandes s’affichent à l’écran. La webcam est optionnelle. L’aperçu et le suivi de visage sont locaux ; seules les coordonnées de la cible arrivent au simulateur. En mode sommeil, la tête repose directement sur le bord du corps et les neuf servos simulés sont relâchés.

À partir de la bêta 8, un clic sur le bouton de mise à jour lance le téléchargement, l’installation silencieuse et le redémarrage lorsqu’une version est disponible. La bêta 7 Windows demande encore un deuxième clic pour installer la bêta 8. Hors ligne, transférer l’installateur par clé USB. Les commandes et la simulation fonctionnent hors ligne dès le premier lancement. Cette édition ne pilote aucun moteur physique.

Sur le prototype Pollen, **Réglages de l’Atelier → Afficher l’électronique** révèle les composants derrière la coque. Chaque nom suit sa pièce quand on oriente la vue ou que la tête bouge. Les capteurs facultatifs portent la mention « option ». La case **Afficher le faisceau Ø9 mm** peut rester cochée en même temps.

## Écouter Reachy et discuter

**Écouter la fusée** joue une scène de 29 secondes, disponible dès l’installation. Reachy répond à deux questions avec la même voix OpenAI Marin. Son débit, ses pauses et son timbre changent entre le jeu et l’histoire du soir. La scène filmée peut être rejouée hors ligne.

Pour discuter, choisir le moteur dans **Voix de Reachy**, puis cliquer une fois sur **Discuter avec Reachy**. Le robot se réveille, écoute et répond après environ 0,9 seconde de pause. Silero VAD v5 détecte la parole sur le PC. Pendant la réponse, l’entrée micro est suspendue ; elle reprend automatiquement après la lecture. **Arrêter l’écoute** libère le micro. On peut aussi écrire une phrase. Un clic sur une émotion utilise le texte saisi et les derniers échanges. La réponse est lue une fois le tour généré. Le geste démarre avec la voix. Le mode automatique OpenAI appelle `play_emotion` à chaque tour pour choisir le geste et la couleur de la voix à partir de la phrase entendue et du dialogue récent. Ce choix utilise une courte génération supplémentaire sur le compte configuré. Le personnage garde une voix légère et enfantine dans le jeu et dans l’histoire du soir. On peut écouter séparément ses 24 extraits sonores dans **Émotions et sons → Sons de Pollen**. [Application de conversation de Pollen](https://github.com/pollen-robotics/reachy_mini_conversation_app) · [Bibliothèque d’émotions](https://huggingface.co/datasets/pollen-robotics/reachy-mini-emotions-library)

Dans **Micro et caméra**, démarre la caméra puis coche **Partager une image avec le moteur vocal à chaque phrase** pour montrer un objet à Reachy. À chaque tour parlé ou écrit, l’Atelier transmet une photo de la webcam sélectionnée à OpenAI Realtime ou Gemini Live. Le suivi du visage fonctionne indépendamment. Couper la caméra ou changer de moteur désactive le partage. L’Atelier ne conserve pas les photos. Le mode vocal local reste audio.

Le menu *Timbre* permet de choisir le jeu ou l’histoire du soir. Le choix automatique prend en compte le dialogue et l’heure. Les commandes vocales de mouvement restent traitées sur place.

| Moteur | Configuration |
| --- | --- |
| OpenAI Realtime | Clé API personnelle avec accès à Realtime. Voix Marin. |
| Gemini Live | Clé Google AI et modèle Live audio disponible sur le compte. Voix Kore. |
| Local Hugging Face | Sur la machine qui héberge les modèles, lancer `speech-to-speech serve`. Dans l’Atelier, indiquer `ws://127.0.0.1:8765/v1/realtime` ou l’adresse IP privée du serveur accessible depuis le robot. La voix et les modèles se règlent sur ce serveur. |

Le microphone de conversation est ouvert à la demande. L’historique reste en mémoire pendant la session. **Enregistrer sur ce PC** conserve la clé du fournisseur dans le coffre d’identifiants du compte système. **Oublier la clé** la supprime. Sans enregistrement, la clé saisie reste en mémoire. En mode cloud, le fournisseur choisi reçoit le texte ou l’audio et le contexte récent, et facture le compte configuré. Pour un essai familial, un adulte peut écouter la démo avant de choisir quel service reçoit les prochaines phrases. Le mode local demande d’installer et de télécharger les modèles sur la machine de calcul. Pour le Pi 4, celle-ci peut être un ordinateur du réseau. [Instructions du serveur local](https://github.com/huggingface/speech-to-speech#connect-your-own-app) · [Exemple Reachy de Hugging Face](https://huggingface.co/blog/local-reachy-mini-conversation)

## Dodo avec la silhouette de Pollen

La coque inférieure porte directement la tête en dodo. Le pied mesure **155 × 155 mm** et la hauteur simulée est de **24 cm** avec les tiges entières. Au réveil, la tête commence par monter verticalement. Dans la vue 3D, faire glisser la souris pour tourner, et maintenir **Maj** ou utiliser le bouton droit en glissant pour le roulis. La molette et les boutons − et + règlent le zoom de 50 à 300 %. Cliquer sur le pourcentage rétablit 100 %. Face, Profil et Trois-quarts rétablissent une vue droite en conservant le zoom.

La [fiche de montage et de mesures](docs/fermeture-interieure.md) décrit les pièces compatibles et les contrôles numériques. Le [rapport sur le modèle de Pollen](docs/rapport-pollen.md) retrace les études précédentes.

## Ancienne version à quatre bossages

Conserver la [coque arrière à quatre bossages et deux butées](corps-interieur/tete-arriere-dodo-butees.stl). Imprimer un [porte-antenne droit](corps-interieur/porte-antenne-droit.stl), un [porte-antenne gauche](corps-interieur/porte-antenne-gauche.stl) et deux [brides identiques](corps-interieur/bride-antenne.stl). Prévoir quatre vis M2 × 12 à tête cylindrique et quatre écrous M2. La bride s’imprime face plane sur le plateau. Les côtés sont ceux du robot.

1. Monter chaque porte-antenne sur l’interface de palonnier existante. Poser l’embout épais de la tige entière dans la mâchoire, contre la petite lèvre en bout. Poser la bride et serrer ses deux vis avec les écrous dans les logements hexagonaux.
2. À la main, présenter la gauche puis la droite derrière la tête. Vérifier que les petits talons touchent les pions de la coque et que les tiges passent à deux profondeurs différentes. Au réveil la droite se relève en premier.
3. Le simulateur mesure **155 × 155 × 322,4 mm** après deux minutes sur les quatre appuis, couple des neuf servos coupé. Les tiges sont à 22,8° et 25,3° de l’horizontale. Les butées correspondent à −76° côté droit et +73° côté gauche. Les masses des pièces et de la visserie sont estimées. Contrôler le calage des palonniers, le serrage et les jeux sur les impressions avant le premier mouvement motorisé.

## Construire

### Émotions et périphériques

Le panneau **Émotions** permet de choisir une famille puis un mouvement. Les vingt trajectoires sont embarquées et dix-huit ont un son associé. **Activer la caméra** ouvre le choix de source avant le démarrage de la capture. L’édition de bureau mémorise séparément la caméra, le micro et la sortie son. **Par défaut** suit le réglage du système.

Dans **Réglages → Pièces à imprimer**, la vue 3D montre le robot en éclaté. Le curseur règle l’écartement depuis la pose assemblée. Clique sur une pièce pour lire son nom de STL et ses dimensions, ou utilise la liste puis **Isoler**. Les gabarits et les obturateurs apparaissent à côté du robot.

Le [guide du Raspberry Pi 4](pi4/README.md) décrit le réveil vocal local, la visée avec les microphones et la caméra, et le calibrage des MG90S.

### Connecteur MCP local

Dans un environnement Python 3.11 ou ultérieur, installer `mcp/requirements.txt`. Enregistrer ensuite le serveur stdio avec `codex mcp add reachy-sim -- "<python absolu>" "<chemin absolu vers mcp/reachy_sim.py>" --engine "<chemin absolu vers reachy-engine.exe>"`. Lancer l’Atelier avant d’utiliser `lire_etat`, `faire_geste` ou `voir_simulation`. Pour une instance de développement, remplacer `--engine` et son chemin par `--port` et le port du simulateur. La caméra et le micro se commandent depuis l’interface de l’Atelier.

Sur Mac, choisir le DMG **arm64** pour une puce Apple ou **x64** pour un processeur Intel. Ouvrir le DMG puis glisser **Atelier Reachy** dans **Applications**. La bêta 7 macOS est distribuée sans notarisation Apple. Son bouton de mise à jour ouvre la liste des versions pour télécharger le DMG suivant.

Les étapes reproductibles et les versions utilisées se trouvent dans [le workflow de release](.github/workflows/release.yml). Python 3.11, Node.js, les fichiers de packaging et les sept modèles avec empreintes SHA-256 sont requis pour produire les binaires. Les modèles sont récupérés lors de la construction, jamais au premier lancement. Les sources Python du simulateur sont dans `simulation/`; la fenêtre et les mises à jour dans `desktop/`.

## Licences

Logiciel du projet sous Apache-2.0. Modèles matériels et adaptations de Pollen Robotics et Varshil Gandhi sous CC BY-NC-SA 4.0. Détecteur de visages pico sous MIT. Les conditions et attributions par composant sont dans [NOTICE](NOTICE) et [licenses](licenses/). [Projet Pollen](https://github.com/pollen-robotics/reachy_mini) · [Sources Varshil](https://github.com/vjg28/diy-reachy-mini/tree/e7bf22fddf20b0f9c679d15e6afb067a741e6447) · [Modèles vocaux Vosk](https://alphacephei.com/vosk/models).
