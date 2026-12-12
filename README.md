# Atelier Reachy · Reachy Mini DIY

**Windows bêta 47** · Ouvrez **Réglages de l’Atelier → Regard** pour comparer les yeux noirs, l’iris bleu glacier et l’aperçu à deux iris avec caméra centrale. La [fixation de l’écran Waveshare](impression-mm/communes/oeil-c3/) utilise le petit œil et le verre de 29,5 mm. Le modèle AliExpress K utilise le [corps raccourci de 9 mm](impression-mm/biellettes-aliexpress/prototype-chapes-K/compact-9mm/).

Atelier Reachy permet d’essayer un petit robot de bureau avant de l’imprimer. Faites-lui dire oui, parlez-lui ou demandez-lui de dormir. Vous pouvez ensuite ouvrir le robot en 3D, suivre un câble et voir quelle bobine de PLA utiliser pour chaque pièce. Ce projet familial indépendant s’inspire du Reachy Mini de Pollen Robotics et du montage DIY de Varshil Gandhi.

**[Télécharger l’Atelier et le ZIP des STL](https://github.com/tienou/reachy-mini-diy/releases)** · [Statut des biellettes Pollen](impression-mm/BIELLETTES-POLLEN-NON-FONCTIONNEL.md)

**[Projets d’impression Kobra S1](docs/impression-kobra-s1/)** · 9 plateaux pour le montage AliExpress K et 3 plateaux optionnels. Le premier essai utilise 13 g de PLA gris. Le pied et les lunettes sont noirs, le corps et la tête blancs.

Le montage AliExpress K s’ouvre par défaut lors d’une première installation. Dans les réglages de la vue 3D, cochez **Masquer les parois extérieures** pour observer les biellettes et les câbles pendant les mouvements. Son [pied noir de 19 mm](impression-mm/biellettes-aliexpress/prototype-chapes-K/coque-prototype/Pied-rehausse-19mm.stl) réduit la hauteur du robot de 2 mm.

Dans **Réglages de l’Atelier → Rotules des six biellettes**, sélectionnez **Pollen** ou **AliExpress K · M3** pour comparer les montages en 3D. L’application mémorise ce choix. La géométrie des chapes AliExpress utilise des cotes estimées. [Résultats sur l’empilage commun et limites pour l’impression](impression-mm/communes/empilage/).

**[Biellettes Pollen sur MG90S — montage non fonctionnel](impression-mm/BIELLETTES-POLLEN-NON-FONCTIONNEL.md).** Ne commandez pas les six biellettes et n’imprimez pas leurs bras. La variante reste visible en simulation. Pour les [chapes AliExpress K M3, le bras corrigé et le témoin S3/S4](impression-mm/biellettes-aliexpress/prototype-chapes-K/) permettent de vérifier une articulation avant d’imprimer le robot.

**Antennes MG90S.** Les deux pastilles utilisent désormais le palonnier court fourni avec le servo. [STL, visserie et montage du premier exemplaire](impression-mm/communes/montage-moyeux-MG90S.md).

**Dernière étude mécanique.** [Empilage du Pi 4, de la Servo 2040 et du haut-parleur, pièces et vérifications](pollen-diy/etudes/henge-sous-roulement/rotation-dans-alesage/flanc-moteur/fixations/). Cette étude utilise le Henge dans le pied. Dans la bêta 33, ouvrez **Réglages → Câbles en vue 3D → Guide JR du plateau** et faites varier la rotation de −90° à +90°. Le ZIP contient le plateau correspondant dans le [dossier empilage](impression-mm/communes/empilage/).

![Le prototype dans le simulateur, tête levée et antennes verticales à gauche, puis tête posée et antennes repliées à droite.](docs/atelier-eveil-dodo.jpg)

## Installer et essayer

| Système | Version disponible | Installation |
| --- | --- | --- |
| Windows x64 | [Installateur EXE](https://github.com/tienou/reachy-mini-diy/releases) | Lancez le fichier EXE. Pour les versions suivantes, utilisez **Mises à jour** dans l’Atelier. |
| Linux x86-64 | [AppImage](https://github.com/tienou/reachy-mini-diy/releases) | Rendez le fichier exécutable. Une session graphique avec OpenGL est nécessaire. Si FUSE 2 est indisponible, utilisez `--appimage-extract-and-run`. |
| macOS | [DMG Apple Silicon et Intel](https://github.com/tienou/reachy-mini-diy/releases) | Ouvrez le DMG puis glissez l’application dans **Applications**. Cette bêta est distribuée sans notarisation Apple. |

**Premier essai sous Windows.** Activez le micro et dites « Réveille-toi », puis « Fais dodo ». La tête se redresse au réveil et vient se poser sur le corps pour dormir. Activez la webcam pour essayer le suivi du visage. La souris permet de tourner autour du robot et la molette règle le zoom.

Le simulateur et les commandes vocales de mouvement fonctionnent hors ligne. Les sept langues embarquées sont le français, l’anglais, l’allemand, l’espagnol, l’italien, le portugais et le néerlandais. Les fonctions décrites ci-dessous correspondent à la bêta 28.

## Préparer une impression

1. Dans **Réglages de l’Atelier → Couleurs des pièces**, choisissez la couleur de la tête, du haut et du bas du corps et de chacun des deux moyeux d’antenne. La palette comprend le bleu glacier et le bleu marine mat ELEGOO. La combinaison est mémorisée.
2. Cochez **Pièces à imprimer**. Écartez les pièces, puis cliquez sur celle qui vous intéresse pour lire le nom du STL, ses dimensions et sa masse de PLA. **Isoler** permet de l’examiner seule.
3. Ouvrez **PLA par couleur** pour préparer les bobines. Les pièces sont regroupées par filament, même lorsque les deux moyeux issus du même STL sont de couleurs différentes.

| Exemple de répartition | Exemplaires | PLA estimé |
| --- | ---: | ---: |
| Blanc · tête, toit des micros et coque du corps | 5 | 481,88 g |
| Bleu glacier · moyeu gauche et moyeu droit | 2 | 5,56 g |
| Noir · monture des lunettes | 1 | 17,74 g |
| Couleur libre · pied, supports, platines, options et gabarits | 26 | 276,19 g |
| **Lot complet** | **34** | **781,37 g** |

Ces estimations incluent les supports, les options et les gabarits. Elles correspondent au lot de référence de 32 STL distincts de la bêta 26, tranchés un par plateau sur une Anycubic Kobra S1 avec une buse de 0,4 mm, des couches de 0,20 mm et 15 % de remplissage. Pour l’impression, utilisez le dossier **impression-mm** du ZIP. [Méthode de calcul du filament](https://github.com/tienou/reachy-mini-diy/blob/v0.1.0-beta.28/docs/filament-impression.md)

## Explorer la mécanique et le câblage

Le prototype reprend la silhouette de Pollen, avec neuf MG90S et les tiges d’antenne entières. **Afficher l’électronique** révèle notamment le Raspberry Pi 4, la Servo 2040 et les composants optionnels. Dans **Câbles en vue 3D**, affichez un fil ou tout le faisceau. Un clic sur un fil indique son départ et son arrivée.

Les jeux et les trajectoires sont vérifiés dans la maquette numérique. Le montage réel demande encore de vérifier les courses des servos, le passage du faisceau et la fermeture sur les pièces imprimées. [Pièces et fixations](https://github.com/tienou/reachy-mini-diy/blob/v0.1.0-beta.28/pollen-diy/montage-fixations.md) · [Schéma de câblage](https://github.com/tienou/reachy-mini-diy/blob/v0.1.0-beta.28/pollen-diy/schema-cablage.svg) · [Étude du dodo et du réveil](https://github.com/tienou/reachy-mini-diy/blob/v0.1.0-beta.28/pollen-diy/repli-dodo.md)

## Parler avec Reachy

Le panneau **Émotions** associe des gestes de tête et d’antennes aux sons de Reachy. Pour une conversation mains libres, choisissez un moteur dans **Voix de Reachy**, puis cliquez sur **Discuter avec Reachy**. Le robot écoute les pauses et reprend l’écoute après sa réponse.

| Moteur | Configuration |
| --- | --- |
| OpenAI Realtime | Clé API personnelle avec accès à Realtime. |
| Gemini Live | Clé Google AI et modèle Live disponible sur le compte. |
| Local Hugging Face | Serveur [speech-to-speech](https://github.com/huggingface/speech-to-speech#connect-your-own-app) et modèles installés sur la machine de calcul. |

Le suivi du visage s’effectue localement et se met en pause en dodo. L’option **Partager une image avec le moteur vocal** permet de joindre une image de la webcam à chaque tour de conversation avec OpenAI ou Gemini. La démo **Écouter la fusée** peut être rejouée hors ligne.

## Construire et développer

- **Construire le robot.** Le guide du Pi 4 décrit le réveil vocal local et la visée vers la voix avec les micros, affinée par la caméra du grand œil. [Guide Raspberry Pi 4](https://github.com/tienou/reachy-mini-diy/blob/v0.1.0-beta.28/pi4/README.md)
- **Reproduire l’application.** La bêta Windows associe un simulateur Python/MuJoCo et une fenêtre Electron. Le workflow indique les dépendances, les modèles vocaux et les tests utilisés pour fabriquer l’installeur. [Sources de la bêta 28](https://github.com/tienou/reachy-mini-diy/tree/v0.1.0-beta.28) · [Construction automatisée](https://github.com/tienou/reachy-mini-diy/blob/v0.1.0-beta.28/.github/workflows/release.yml)
- **Piloter le simulateur depuis Codex.** Le connecteur MCP local expose `lire_etat`, `faire_geste` et `voir_simulation`. Lancez l’Atelier, puis configurez le serveur avec le chemin du moteur installé. [Connecteur et dépendances](https://github.com/tienou/reachy-mini-diy/tree/v0.1.0-beta.28/mcp)

## Origines et licences

Le logiciel du projet est sous licence Apache-2.0. Les modèles matériels et adaptations de Pollen Robotics et de Varshil Gandhi sont sous CC BY-NC-SA 4.0. Les conditions propres aux modèles vocaux et aux composants tiers figurent dans les notices. [Pollen Robotics](https://github.com/pollen-robotics/reachy_mini) · [Projet de Varshil Gandhi](https://github.com/vjg28/diy-reachy-mini) · [Attributions](https://github.com/tienou/reachy-mini-diy/blob/v0.1.0-beta.28/NOTICE) · [Licences des composants](https://github.com/tienou/reachy-mini-diy/tree/v0.1.0-beta.28/licenses)
