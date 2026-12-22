# Atelier Reachy · Reachy Mini DIY

Faites un signe de tête à Reachy, essayez ses expressions et observez comment il se replie pour dormir. Le simulateur fonctionne sans robot. Il permet aussi de démonter virtuellement la tête, de suivre les câbles et de préparer les pièces à imprimer.

**[Télécharger l’Atelier et les STL](https://github.com/tienou/reachy-mini-diy/releases)** · [Kobra S1 52.6 · Pollen R2 et AliExpress K](docs/impression-kobra-s1/) · [Guide du montage actuel](impression-mm/fermeture-commune/) · [Démarrer sur Raspberry Pi 4](pi4/)

![Vue Visage dans le simulateur avec les deux iris et la caméra au centre du pont noir](docs/visage-52.png)

## Impression Kobra S1 · Édition 52.6

[**ZIP Pollen R2**](https://github.com/tienou/reachy-mini-diy/releases/download/kobra-s1-52.6/Kobra-S1-Pollen-R2-52.6.zip) · [**ZIP AliExpress K**](https://github.com/tienou/reachy-mini-diy/releases/download/kobra-s1-52.6/Kobra-S1-AliExpress-K-52.6.zip) · [Comparer les montages et choisir les plateaux](docs/impression-kobra-s1/)

Chaque montage comprend 20 projets 3MF, dont 17 communs. Cette édition intègre le pied L7 seul, la SparkFun Micro SEN-21336 et le DualEye 1,28″. Le cou est blanc et les bras sont gris. Commencez par les gabarits 00A et 00B. La traverse du palonnier de rotation reste à vérifier sur le matériel réel.

## Atelier et STL de la bêta 52 · Deux iris et caméra centrale

Cliquez sur **Visage**, puis faites glisser la souris pour examiner les cerclages. Les deux verres de montre affleurent leurs montures. Le pont noir droit mesure 10 mm de haut. La caméra avance de 0,75 mm grâce à un logement creusé dans la tête. Le galbe extérieur reste inchangé.

- **Simulation** · Choisissez les rotules dans les réglages. Masquez les parois pour observer les neuf servos ou cliquez sur un câble pour en identifier les extrémités. Les deux variantes utilisent un corps de 160 mm de large.
- **Impression** · Le ZIP de 36 références contient les [pièces communes](impression-mm/fermeture-commune/01-commun/), les deux variantes et les tracés de câblage. Les 36 références ne sont pas toutes nécessaires au même robot.
- **Montage réel de la bêta 52** · Les chapes AliExpress K restent expérimentales. Les [biellettes Pollen sur MG90S](impression-mm/BIELLETTES-POLLEN-NON-FONCTIONNEL.md) restent réservées à la simulation. Les essais numériques ne remplacent pas un montage à blanc.

## Installer et essayer

| Système | Version disponible | Installation |
| --- | --- | --- |
| Windows x64 | [Installateur EXE](https://github.com/tienou/reachy-mini-diy/releases) | Lancez le fichier EXE. Pour les versions suivantes, utilisez **Mises à jour** dans l’Atelier. |
| Linux x86-64 | [AppImage](https://github.com/tienou/reachy-mini-diy/releases) | Rendez le fichier exécutable. Une session graphique avec OpenGL est nécessaire. Si FUSE 2 est indisponible, utilisez `--appimage-extract-and-run`. |
| macOS | [DMG Apple Silicon et Intel](https://github.com/tienou/reachy-mini-diy/releases) | Ouvrez le DMG puis glissez l’application dans **Applications**. Cette bêta est distribuée sans notarisation Apple. |

**Premier essai.** Activez le micro et dites « Réveille-toi », puis « Fais dodo ». La tête se redresse au réveil et vient se poser sur le corps pour dormir. Activez la webcam pour essayer le suivi du visage. La souris permet de tourner autour du robot et la molette règle le zoom.

Le simulateur et les commandes vocales de mouvement fonctionnent hors ligne. Les sept langues embarquées sont le français, l’anglais, l’allemand, l’espagnol, l’italien, le portugais et le néerlandais.

## Préparer une impression

1. Dans **Réglages de l’Atelier → Couleurs des pièces**, choisissez la couleur de la tête, du haut et du bas du corps et de chacun des deux moyeux d’antenne. La palette comprend le bleu glacier et le bleu marine mat ELEGOO. La combinaison est mémorisée.
2. Cochez **Pièces à imprimer**. Écartez les pièces, puis cliquez sur celle qui vous intéresse pour lire le nom du STL, ses dimensions et sa masse de PLA. **Isoler** permet de l’examiner seule.
3. Ouvrez **PLA par couleur** pour préparer les bobines. Les pièces sont regroupées par filament, même lorsque les deux moyeux issus du même STL sont de couleurs différentes.

4. Pour les [projets Kobra S1 52.6](docs/impression-kobra-s1/), utilisez le dos, la façade et la monture du même lot. Pour les STL de la bêta 52, conservez ensemble `facade-centrale.stl`, `monture.stl` et `Platine-camera.stl` de la bêta 52.

[Voir la coupe du logement](impression-mm/fermeture-commune/coupe-camera.png) · La paroi mesure 0,40 mm au bord de l’ouverture. Le jeu théorique avec le barillet est de 0,30 mm. Vérifiez la liberté de la lentille et les quatre coins de l’image avant collage. Le champ réel de 92° reste à mesurer.

## Parler avec Reachy

Le panneau **Émotions** associe des gestes de tête et d’antennes aux sons de Reachy. Pour une conversation mains libres, choisissez un moteur dans **Voix de Reachy**, puis cliquez sur **Discuter avec Reachy**. Le robot écoute les pauses et reprend l’écoute après sa réponse.

| Moteur | Configuration |
| --- | --- |
| OpenAI Realtime | Clé API personnelle avec accès à Realtime. |
| Gemini Live | Clé Google AI et modèle Live disponible sur le compte. |
| Local Hugging Face | Serveur [speech-to-speech](https://github.com/huggingface/speech-to-speech#connect-your-own-app) et modèles installés sur la machine de calcul. |

Le suivi du visage s’effectue localement et se met en pause en dodo. L’option **Partager une image avec le moteur vocal** permet de joindre une image de la webcam à chaque tour de conversation avec OpenAI ou Gemini. La démo **Écouter la fusée** peut être rejouée hors ligne.

## Construire et développer

- Le [guide Pi 4](pi4/README.md) décrit le pilotage local. La caméra est désormais au centre des lunettes.
- La fenêtre Electron communique avec le simulateur Python et MuJoCo. Le [workflow de construction](.github/workflows/release.yml) détaille les dépendances, les sept modèles vocaux et les tests.
- Le [connecteur MCP local](mcp/) expose `lire_etat`, `faire_geste` et `voir_simulation`.

## Origines et licences

Le logiciel du projet est sous licence Apache-2.0. Les modèles matériels et adaptations de Pollen Robotics et de Varshil Gandhi sont sous CC BY-NC-SA 4.0. Les conditions propres aux modèles vocaux et aux composants tiers figurent dans les notices. [Pollen Robotics](https://github.com/pollen-robotics/reachy_mini) · [Projet de Varshil Gandhi](https://github.com/vjg28/diy-reachy-mini) · [Attributions](NOTICE) · [Licences des composants](licenses/)
