# Reachy Mini DIY · Atelier Reachy

Atelier familial indépendant dérivé du Reachy Mini de Pollen Robotics et de l’adaptation de Varshil Gandhi. Simulateur MuJoCo d’un robot à biellettes de 105 mm, neuf servos, webcam et commandes vocales locales.

## Installer

Télécharger la [version bêta depuis les releases](https://github.com/tienou/reachy-mini-diy/releases). Choisir l’installateur **Windows x64** ou l’**AppImage Linux x86-64**. Sous Linux, autoriser l’exécution du fichier dans ses propriétés. Une session graphique avec OpenGL est nécessaire. Selon la distribution, AppImage peut nécessiter FUSE 2 ; l’option `--appimage-extract-and-run` permet aussi l’extraction. Sous Windows, l’installateur de cette première version est distribué sans certificat de signature commerciale.

Les deux éditions embarquent le moteur, une fenêtre dédiée et sept petits modèles de voix : français, anglais, allemand, espagnol, italien, portugais et néerlandais. Choisir la langue puis activer le micro. Les exemples de commandes s’affichent à l’écran. La webcam est optionnelle. L’aperçu et le suivi de visage sont locaux ; seules les coordonnées de la cible arrivent au simulateur. En mode sommeil, la tête repose sur quatre appuis et les neuf servos simulés sont relâchés.

Pour actualiser une installation, utiliser le bouton de mise à jour avec Internet, ou transférer la nouvelle release par clé USB. Les commandes et la simulation fonctionnent hors ligne dès le premier lancement. Cette édition ne pilote aucun moteur physique.

## Construire

### Émotions et périphériques

Le panneau **Émotions** permet de choisir une famille puis un mouvement. Les vingt trajectoires sont embarquées et dix-huit ont un son associé. **Activer la caméra** ouvre le choix de source avant le démarrage de la capture. L’édition de bureau mémorise séparément la caméra, le micro et la sortie son. **Par défaut** suit le réglage du système.

### Connecteur MCP local

Dans un environnement Python 3.11 ou ultérieur, installer `mcp/requirements.txt`. Enregistrer ensuite le serveur stdio avec `codex mcp add reachy-sim -- "<python absolu>" "<chemin absolu vers mcp/reachy_sim.py>" --engine "<chemin absolu vers reachy-engine.exe>"`. Lancer l’Atelier avant d’utiliser `lire_etat`, `faire_geste` ou `voir_simulation`. Pour une instance de développement, remplacer `--engine` et son chemin par `--port` et le port du simulateur. La caméra et le micro se commandent depuis l’interface de l’Atelier.

Sur Mac, choisir le DMG **arm64** pour une puce Apple ou **x64** pour un processeur Intel. Ouvrir le DMG puis glisser **Atelier Reachy** dans **Applications**. Cette bêta est distribuée sans notarisation Apple. Le bouton de mise à jour ouvre la liste des versions pour télécharger le DMG suivant.

Les étapes reproductibles et les versions utilisées se trouvent dans [le workflow de release](.github/workflows/release.yml). Python 3.11, Node.js, les fichiers de packaging et les sept modèles avec empreintes SHA-256 sont requis pour produire les binaires. Les modèles sont récupérés lors de la construction, jamais au premier lancement. Les sources Python du simulateur sont dans `simulation/`; la fenêtre et les mises à jour dans `desktop/`.

## Licences

Logiciel du projet sous Apache-2.0. Modèles matériels et adaptations de Pollen Robotics et Varshil Gandhi sous CC BY-NC-SA 4.0. Détecteur de visages pico sous MIT. Les conditions et attributions par composant sont dans [NOTICE](NOTICE) et [licenses](licenses/). [Projet Pollen](https://github.com/pollen-robotics/reachy_mini) · [Sources Varshil](https://github.com/vjg28/diy-reachy-mini/tree/e7bf22fddf20b0f9c679d15e6afb067a741e6447) · [Modèles vocaux Vosk](https://alphacephei.com/vosk/models).
