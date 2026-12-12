# Petit œil · Waveshare ESP32-C3-LCD-0.71

Cette option conserve la caméra OV4689 dans le grand œil et le pont noir plein. Le petit œil reçoit le module nu Waveshare 29327 et un verre plat de montre Ø29,5 × 1 mm. L’aperçu à deux iris dans l’Atelier sert à comparer les regards. Les deux STL correspondent au montage à un écran.

## Pièces et montage

1. Imprimer **Support-oeil-C3.stl** et **Pont-oeil-C3.stl** en noir mat, à 100 % en mm, avec les faces planes déjà orientées vers le plateau. Ces pièces remplacent la lentille factice et le cache D30.
2. Introduire le verre par l’arrière des lunettes. Le centrer contre la lèvre, puis immobiliser son pourtour avec trois petits points de silicone neutre compatible avec les matériaux. La réserve axiale nominale est de 0,34 mm.
3. Monter la traverse sur les deux inserts M2 du module à l’aide des deux trous intérieurs espacés de 11,59 mm. Présenter deux vis M2 × 5 mm à tête plate non fraisée, sous réserve de profondeur des inserts réels. La traverse de 2,6 mm laisse 2,4 mm de prise. Garder les boutons et l’antenne radio dégagés.
4. Placer l’afficheur face au tunnel et visser les deux trous extérieurs de la traverse aux colonnettes imprimées. Les avant-trous Ø1,68 mm sont espacés de 23,7 mm. Utiliser deux M2 × 6 mm après essai du taraudage. Le module repose sur ses inserts. Vérifier le jeu nominal de 0,35 mm devant la dalle avant serrage.
5. Brancher la fiche USB-C avant de fermer la tête. Vue de face, orienter la fiche vers le grand œil et 15° vers le bas. Enfoncer le support jusqu’à ce que sa collerette porte sur la face arrière des lunettes. Après essai, le retenir par deux points de colle compatibles avec le filament sur la périphérie de la collerette, loin du verre et du module. La dalle se trouve à 10,5 mm derrière le verre. Corriger la rotation du dessin dans le logiciel de l’écran.

## Câble et dodo

Le schéma de Waveshare relie le rétroéclairage au 3,3 V via une résistance. Pour éteindre le module entier en fin de descente, utiliser une dérivation du 5 V commuté en sortie de Q2 et la masse commune vers une fiche USB-C d’alimentation. Le Pi garde ses propres ports USB actifs pour les micros et la caméra. Le module fonctionne sans batterie. Pendant l’utilisation, sa seule source d’alimentation doit être la branche Q2. Pour programmer le module en USB, débrancher d’abord le câble d’alimentation du robot côté écran.

Le pilotage des animations par Bluetooth ou Wi-Fi demande un programme sur l’ESP32-C3 et une liaison logicielle avec le Pi. La bêta Windows simule l’affichage. La consommation et les transitoires sur le 5 V des servos restent à contrôler sur le robot physique.

## Passage dans le cou

Utiliser une fiche droite dont la partie extérieure tient dans 12 × 20 × 7 mm. Les calculs ont utilisé une gaine de câble Ø3 mm dans la tête, puis une paire très souple pour traverser le cou. Garder les fiches et les raccordements hors de la zone mobile. La sortie du fil contourne la caméra en direction de la bride. Le faisceau s’ouvre sur le côté en retirant son chapeau.

Sur le parcours étudié, prévoir environ 95 mm de Q2 au regroupement, 145 mm de là au milieu de la bride, 11 mm jusqu’à la séparation dans la tête et 52 mm jusqu’à la sortie de fiche. Préparer plus long et ajuster sur le montage. La cote **153,2 mm** va du premier repère inférieur du faisceau au centre de la bride, tête soutenue au maximum. Le fil rejoint le faisceau au deuxième repère. Régler la boucle vers l’intérieur de la coque et vérifier la descente manuellement.

**Mesurer le faisceau avant fermeture.** La gorge mesure 8,9 mm au serrage. La simulation contrôle l’enveloppe extérieure Ø9 mm. Avec les deux rubans JR de 7,25 × 2,05 mm, les deux USB Ø4 et Ø3,4 mm et la paire HP Ø2,8 mm des gabarits initiaux, ajouter un troisième USB rond Ø3 mm dépasse déjà la section disponible. Les fils réels devront être plus fins. Viser un toron fini de 8,6 à 8,8 mm avec maintien dans la bride. Vérifier la tenue et la souplesse avant de mettre sous tension. Le plus petit rayon de l’axe calculé est de 5,95 mm dans le cou et de 5,12 mm dans la tête.

Les contrôles numériques portent sur 5 581 positions du montage AliExpress K et 5 450 de l’étude Pollen en miroir. Les résultats pour Pollen concernent uniquement le passage étudié. Dans mesures.json, chaque liste de contrôle décrit la borne de jeu estimée en mm, l’indice de pose, l’indice sur la gaine, le pas maximal des triangles et le jeu sur la pose témoin. Le contact avec la gorge au serrage est voulu.

[Plan et STEP Waveshare](https://docs.waveshare.com/ESP32-C3-LCD-0.71/Resources-And-Documents) · [Schéma électrique](https://files.waveshare.com/wiki/ESP32-C3-LCD-0.71/ESP32-C3-LCD-0.71-Schematic.pdf)
