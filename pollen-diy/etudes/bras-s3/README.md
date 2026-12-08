# Essai du palonnier MG90S de 40 mm pour la biellette Pollen n° 3

**Ne pas lancer une série de palonniers ni retourner les chapes sur la base de cet essai.** La biellette pivote sur sa bille, mais la coque et l'écrou frein occupent en partie le même volume pendant la descente et la remontée.

![Branche S3 isolée au repos et au réveil](dodo-reveil-S3.png)

## Ce qui a été assemblé

Le STL expérimental relie l'axe du MG90S à la bille inférieure avec exactement 40 mm d'entraxe. Il utilise le palonnier cannelé fourni avec le servo et sa vis centrale. Les fixations M2 à ±9 mm et l'épaisseur des ailes de 1,7 mm sont des hypothèses à mesurer sur le palonnier réel. Le trou distal mesure 3,2 mm, pour une portée épaisse de 3,5 mm. Le modèle de biellette de Pollen a un entraxe de 85 mm.

La vis M3 × 18 est placée depuis la bille, l'écrou frein de 5,5 mm sur plats et 4 mm de hauteur derrière le bras. La tête fraisée est modélisée à 90°, Ø6 mm, avec un alésage de bille cylindrique et une extrémité de vis qui dépasse l'écrou de 0,65 mm. Ces enveloppes nominales supposent une tête et une portée sans déformation. Le STL d'essai représente uniquement la pièce imprimée.

[Maillage Pollen de la biellette](https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/descriptions/reachy_mini/mjcf/assets/stewart_link_rod.stl) · [Maillage de la bille](https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/descriptions/reachy_mini/mjcf/assets/stewart_link_ball.stl) · [Vue de montage Pollen](https://huggingface.co/spaces/pollen-robotics/Reachy_Mini_Assembly_Guide/resolve/main/assets/step12.jpg)

## Mesures

| Contrôle | Descente (516 poses) | Réveil (1 833 poses) |
| --- | ---: | ---: |
| Adaptateur ↔ œil de biellette, plus petit jeu observé | 1,09 mm | 0,72 mm |
| Vis M3 × 18 ↔ œil de biellette, plus petit jeu observé | 1,00 mm | 0,66 mm |
| Écrou ↔ coque supérieure du corps | collision | collision |
| Volume commun écrou/coque sur une pose témoin | 0,57 mm³ | 5,98 mm³ |
| Dont volume commun même en faisant tourner l'écrou | au moins 0,03 mm³ | au moins 4,29 mm³ |

Ce dernier contrôle utilise l'anneau inscrit dans les six pans. Le volume annoncé est un volume de pénétration en CAO, pas une profondeur à retirer. Le montage touche également, suivant la pose, le couvercle du DHT22, la platine électronique et le palonnier voisin. La présence de la coque suffit à écarter la configuration même si on retire le DHT22.

## Reproduire l'essai

Depuis ce dossier, avec l'interpréteur Python du projet, lancer successivement `controle.py`, `temoin_ecrou.py` et `apercu.py`. Le premier construit la scène modifiée dans `build/essai-bras-s3` et analyse les poses de `build/variante-46-pleine/cycle.npz`. Il faut disposer de la scène et du cycle de référence de cette variante. Le STL imprimable est en millimètres.

La cinématique MuJoCo est rejouée sur les positions enregistrées. Les distances sont calculées sur les surfaces triangulées, avec subdivision et une borne de déplacement sur les poses intermédiaires (tolérance 0,03 mm). Les collisions sont confirmées par intersection des solides. Le calcul porte sur les pièces ajoutées et les obstacles solides visibles de la scène ; les contacts intentionnels dans l'assemblage sont exclus. Les flexions du PLA, le jeu de cannelure, le couple réel, les fils souples et la visserie supérieure n'ont pas été qualifiés. Les autres branches restent dans la configuration de référence.

## Deuxième essai · vis inversée sur S3

**Conserver les chapes.** L’écrou frein passe côté bille. Dans cette position, il dégage la coque mais empiète sur l’œil de la biellette au réveil. Deux montages gardent le MG90S, l’entraxe de 40 mm et la même vis M3 × 18.

| Paire contrôlée | Descente · 516 poses | Réveil · 1 833 poses |
| --- | --- | --- |
| Tête de vis / coque, dans le trou droit existant | Collision | Collision |
| Tête de vis / coque, dans une fraisure à 90° (tête affleurante) | Environ 0,26 mm | Collision |
| Écrou / œil de biellette, dans les deux montages | Contact dans l’orientation testée | Collision pour toute orientation des six pans du gabarit |
| Adaptateur / coque, dans les deux montages | Collision | Collision |

À la pose 564 du réveil, la tête de vis et la coque partagent 0,596 mm³ avec le trou droit et 0,117 mm³ avec la fraisure. L’écrou a également un volume commun avec l’œil de biellette au réveil, même si on ne garde que l’anneau inscrit entre les six pans. Le calcul porte sur un écrou à six pans droits de 5,5 mm sur plats et 4 mm de hauteur. Les chanfreins du matériel réel, les déformations et les tolérances d’impression restent à mesurer. La vis dépasse l’écrou de 0,75 mm dans le trou droit et de 2,25 mm avec la fraisure.

Pour reproduire, lancer successivement `controle.py --variante inversee`, `controle.py --variante inversee-fraisee`, puis `controle_ecrou_inverse.py`. Les scènes d’essai et leurs maillages sont générés dans deux sous-dossiers de build. [Mesures du montage inversé](mesures-inversee.json) · [Mesures avec fraisure](mesures-inversee-fraisee.json) · [Vérification des six pans et poses témoins](controle-ecrou-inverse.json).

## Troisième essai · vis dans le sens Pollen et écrou logé

**La branche S3 passe au dodo et au réveil dans cette variante. Garder les chapes jusqu’à un essai du montage réel.** L’étude couvre S3 équipée de la biellette Pollen. Les cinq autres branches conservent leurs palonniers de référence.

[Adaptateur d’essai imprimable](adaptateur-S3-40mm-ecrou-loge.stl) · [Coque avec poche du DHT22 déportée](coque-S3-poche-DHT22.stl)

### Montage

- Vis fraisée M3 × 18 depuis la bille. L’écrou frein M3 de 5,5 mm sur plats et 4 mm de hauteur entre par le dessous du bras, face métallique vers la bille. Le logement fait 5,85 mm sur plats et 4 mm de profondeur, avec 1,7 mm de matière sur l’axe entre l’écrou et la bille. La vis dépasse de 2,45 mm côté coque. L’entraxe servo–bille reste de 40 mm.
- Deux vis M2 à tête fraisée de 6 mm et deux écrous minces de 1,6 mm fixent le bras sur le palonnier fourni avec le MG90S. **Vérifier les deux trous à ±9 mm du centre** et l’épaisseur d’aile de 1,7 mm sur le modèle livré. Le moyeu cannelé et sa vis centrale restent ceux du servo.
- La poche du DHT22 déplace la partie intérieure de 7 mm tangentiellement et de 1 mm vers l’intérieur. Sa partie proche de la grille conserve la position d’origine. Réutiliser le même couvercle, ses deux points de vissage et les trois fentes extérieures. Le capteur a 0,90 mm de jeu avec la paroi native. Le tracé du [fil optionnel](fil-dht22.json) suit la cassette sur son dernier tronçon.

### Résultats

Minima observés sur les maillages avec le balayage géométrique des poses enregistrées. La tolérance de recherche est de 0,03 mm. Les bornes inférieures par paire figurent dans les fichiers de mesures.

| Pièces en regard | Descente · 516 poses | Réveil · 1 833 poses |
| --- | ---: | ---: |
| Écrou ↔ coque | 4,36 mm | 3,66 mm |
| Vis M3 × 18 ↔ coque | 4,81 mm | 4,09 mm |
| Adaptateur ↔ coque | 2,93 mm | 2,23 mm |
| Adaptateur ↔ œil de biellette | 1,88 mm | 1,44 mm |
| Vis ↔ œil de biellette | 1,00 mm | 0,66 mm |
| Adaptateur ↔ palonnier nº 4 | 0,50 mm | 0,50 mm |
| Adaptateur ↔ fil optionnel du DHT22 | 3,10 mm | 3,22 mm |

Sans la retouche du logement du DHT22, la poche hexagonale seule laisse des collisions avec la coque et le couvercle. Après retouche, les paires contrôlées passent dans les deux sens. Le contrôle complémentaire des pièces mobiles Pollen proches de la nouvelle cassette porte sur 72 paires par phase. Le contrôle des fils porte sur S3 et le DHT22. La dimension des têtes des vis du couvercle (Ø4 × 1,6 mm) est une hypothèse.

Le simulateur a également rejoué le repos de 120 s sans couple, avec les quatre zones d’appui en charge sur les 120 relevés. Au réveil, l’écart final au neutre atteint 0,058 mm en translation et 0,11° en orientation. La simulation emploie les inerties et limites de couple de référence de l’Atelier. La rigidité du bras imprimé, les dispersions du servo et des fixations et la tenue du PLA sous serrage restent à éprouver.

[Mesures avant retouche](mesures-captif.json) · [Balayage après retouche](mesures-captif-coque.json) · [Détail des jeux et des fils](detail-captif-coque.json) · [Cycle dodo et réveil](cycle-captif-coque.json) · [Contrôle de la coque](retouche-coque.json) · [Branches voisines](controle-voisins-captif.json)

Reproduire les balayages avec `controle.py --variante captif`, puis `controle.py --variante captif-coque` et `qualifier_captif.py`. Les STL sont en millimètres. La coque conserve le repère du projet ; utiliser la fonction de pose sur le plateau du trancheur.

## STL actuel · embase S3 orientée à 60°

[STL à imprimer pour l’essai sur S3](adaptateur-S3-40mm-ecrou-loge.stl) · [Vue de montage, côté têtes de vis](montage-S3-60deg.png)

L’axe reliant les deux perçages M2 fait désormais **60°** avec la ligne qui va du centre du MG90S à la bille. Le bras garde ses **40 mm** et la même poche pour l’écrou frein M3. Au montage, aligner le palonnier double fourni avec les deux perçages, placer le servo au neutre puis monter l’ensemble sur sa cannelure en suivant l’orientation du bras S3 au neutre. Vérifier le réglage de zéro de S3 avec le palonnier réel. L’étude suppose deux trous opposés à 9 mm du centre, soit 18 mm d’entraxe, et des ailes de 1,7 mm d’épaisseur.

| Jeu avec le palonnier nº 4 | Descente (516 poses) | Réveil (1 833 poses) |
| --- | ---: | ---: |
| Adaptateur nº 3 | 3,54 mm | 3,84 mm |
| Palonnier double du MG90S nº 3 | 3,59 mm | 3,89 mm |
| Fixations M2 de S3 | 3,73 mm | 4,03 mm |

La borne inférieure calculée pour l’adaptateur atteint respectivement **3,51 mm** et **3,80 mm** sur les poses enregistrées. Les 3 mm concernent le palonnier nº 4. Le plus petit jeu relevé avec la contre-plaque Henge/Servo 2040 est de 0,58 mm (visserie M2). L’adaptateur passe à 1,13 mm de la Servo 2040. Le fil optionnel du DHT22 passe à 0,78 mm des fixations M2. L’écrou M3 garde 4,36 mm à la descente et 3,66 mm au réveil côté coque.

Le cycle dynamique de référence a été relancé sur la scène révisée et ses positions ont été comparées à celles du balayage géométrique. Au dodo, les quatre zones d’appui sont chargées pendant les 120 relevés à 1 Hz, couple nul. Au réveil, l’erreur finale au neutre vaut 0,058 mm et 0,11°. Les inerties et les paramètres des servos sont ceux du simulateur de référence. Le STL livré a été rechargé : un solide fermé et un écart de volume symétrique inférieur à 0,001 mm³ avec le maillage de la scène, après remise sur le plateau.

[Balayage des pièces](mesures-captif-60deg.json) · [Jeux avec les fils et la coque](detail-captif-60deg.json) · [Cycle simulé](cycle-captif-60deg.json). Reproduire avec `controle.py --variante captif-60deg` puis `qualifier_captif.py --variante captif-60deg`.

## Deux dégagements autour des fixations M2

Sur les 516 poses de la descente et les 1 833 du réveil, ramener les fixations de ±9 mm à ±6 mm donne 3,28 mm avec le fil DHT22 et seulement 1,17 mm avec la contre-plaque. Cette piste demande également un palonnier dont les trous correspondent. À ±9 mm, une embase à 0° donne 3,55 mm ou plus côté fil mais seulement 0,55 mm côté contre-plaque. Plusieurs orientations essayées touchent la plaque. Le STL distribué conserve donc l’embase à 60° et ±9 mm. Une correction commune demanderait une retouche locale de la contre-plaque et un guidage différent du fil, à contrôler aussi avec les composants portés par la plaque.

[Balayage des entraxes](etude-recentrage-m2.json) · [Balayage des orientations](etude-orientation-m2.json).

### Encoche et détours du fil, avec les fixations conservées à ±9 mm et 60°

**Résultat de la révision 2.** Les essais exploratoires ci-dessous ont servi à sélectionner l’encoche et un autre passage, plus bas, pour le fil. Le [rapport de la révision 2](../../../impression-mm/passage-dht22/README.md) présente la rigidité comparée et les jeux mesurés. Les deux contre-plaques du dossier d’impression intègrent désormais l’encoche. Le [plan à l’échelle 1](../../../impression-mm/passage-dht22/plan-dht22.svg) indique le trajet qualifié pour la cassette DHT22 déportée.

Pour rejouer ce contrôle à partir du dépôt, extraire l’[assemblage S3 d’origine de la bêta 28](https://github.com/tienou/reachy-mini-diy/releases/download/v0.1.0-beta.28/Reachy-assemblage-S3-v0.1.0-beta.28.zip) dans `build/essai-bras-s3-captif-60deg/`. Depuis la racine, avec les dépendances CAO du projet, lancer les commandes suivantes. Le premier appel reconstitue le cycle de référence si nécessaire. Les résultats sont écrits dans `build/controle-encoche/`.

```text
python pollen-diy/etudes/bras-s3/assembler_encoche.py
python pollen-diy/etudes/bras-s3/controle_fil_encoche.py impression-mm/passage-dht22/fil-dht22.json
python pollen-diy/etudes/bras-s3/rigidite_encoche.py 0.7
python pollen-diy/etudes/bras-s3/rigidite_encoche.py 0.7 --sans-radar
```

Une encoche calculée sur le volume balayé des fixations, majoré de 3,2 mm, retire 214 mm³ de la contre-plaque (24 804 mm³). Le maillage reste d’un seul tenant. Le minimum mesuré est de 3,17 mm à la descente et de 3,14 mm au réveil. La rigidité locale et l’épaisseur résiduelle des points de fixation restent à qualifier.

Pour le DHT22, décaler progressivement le milieu du trajet de 5 mm vers −X donne 4,98 mm côté M2, mais le fil touche le boîtier du MG90S S3 et la contre-plaque au neutre. Un décalage de 5 mm vers −Z donne 4,90 mm côté M2 mais touche la platine électronique. Les deux essais gardent les extrémités du fil fixes. Aucun de ces détours n’est repris dans les pièces à imprimer.
