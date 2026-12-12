# Reachy Mini DIY · AliExpress K · version raccourcie de 9 mm

Ces trois pièces vont ensemble sur le montage AliExpress K à biellettes de 85 mm entre centres, avec haut-parleur MakerMind collé. Utiliser les autres pièces de la bêta 45. Ce kit remplace trois pièces. Les anciens plateaux de tranchage de la bêta 45 contiennent les anciennes géométries.

| STL | Remplace | Montage |
| --- | --- | --- |
| Pied-14mm-Q1.stl | Pied-rehausse-19mm.stl | Pied noir, fond remonté de 5 mm. Le nom 14 mm désigne la rehausse. La pièce mesure 27,85 mm du fond à la lèvre. |
| Corps-bas-Q2.stl | Corps inférieur équipé, sous la jupe | Coque blanche raccourcie de 4 mm avec console intérieure côté droit du plan. |
| Jupe-K-EXT.stl | jupe-collage-K.stl | Blanc. Les quatre plots du Pi sont recalés et une ouverture dégage les fils du bornier EXT. |

Imprimer à 100 % en millimètres. La console de Q2 se projette vers l’intérieur de la coque. Contrôler ses surplombs dans le trancheur. Le pied et le corps tournant sont deux pièces distinctes.

## Ordre de montage

1. Repérer l’axe du MG90S de rotation. Sur le [plan des trajets](passages.svg), les prises sont à gauche. X augmente vers la droite, Y vers le haut du dessin. Les positions en Z des fichiers de mesures utilisent le repère du robot, avant mise à plat de chaque STL.
2. Poser Q1, Pololu 2814, à plat sur le bossage du pied sous la cartouche USB-C. Centre X −35 et Y +12 mm. Orienter le côté de 22,86 mm suivant Y. Utiliser un adhésif double face isolant de 1 mm sur la portée centrale de 10 × 12 mm. Garder les soudures et le curseur dégagés. La face inférieure de la carte arrive à Z −8,2 mm.
3. Installer le Henge 5 mm plus haut que sur la bêta 45, au centre X −2 et Y 0, avec sa face inférieure à 1,55 mm du fond intérieur. F1 et F2 restent aux emplacements du montage précédent. La paire venant du module PD contourne le Henge par le haut du dessin jusqu’à F1. La sortie de F1 rejoint Q1 par le bas. La sortie de Q1 rejoint l’entrée du Henge. Une sortie du Henge alimente F2, l’autre alimente le Pi.
4. Mettre les deux fils isolés de chaque alimentation côte à côte dans leur passage près du moteur. La simulation utilise un diamètre extérieur maximal de 2,8 mm par fil pour F2 et 2,4 mm pour le Pi. Ces cotes concernent la gaine. Mesurer les fils en main avant fermeture. Guider les sorties sur la partie fixe. Laisser les deux U se déployer librement au-dessus du plateau. Les fils du même U peuvent se toucher par leur isolant. La portion libre modélisée de la paire F2 occupe environ 101 et 108 mm selon le brin, celle du Pi 94 et 99 mm. Ces valeurs excluent les liaisons aux prises.
5. Poser Q2, Pololu 2815, à plat sur la console du corps. Centre X +57 et Y +14 mm, grand côté suivant X. Poser 1 mm de double face isolant au centre, hors pointes de soudure. Face inférieure à Z 56,5 mm. L’entrée arrive du côté Y faible. La paire de sortie passe par l’ouverture de la jupe jusqu’au bornier EXT. Souder les conducteurs à plat, isoler les extrémités métalliques et conserver un accès au curseur. Les emplacements des plots de soudure et les rayons réels des fils restent à confirmer sur les cartes.
6. Fixer le Pi sur les plots de la nouvelle jupe. La position absolue du Pi varie de +2 mm en X, +2 en Y et −3 en Z. La Servo 2040, le haut-parleur, la tête et le mécanisme descendent ensemble de 4 mm. JR1 s’écarte du passage d’alimentation et JR13 passe au-dessus de la paire du Pi. Vérifier que les fils gardent leur place pendant un cycle lent avant utilisation.

## Contrôles numériques

La hauteur prévue atteint 455,05 mm éveillé et 263,36 mm au repos. Le contrôle porte sur les modifications de cette variante. Le mouvement est rejoué à partir des trajectoires AliExpress K avec les pièces déplacées. La position relative entre tête et haut de coque reste celle du modèle de départ. Le calcul ne reproduit ni la raideur des fils ni les tolérances de montage.

| Zone | Jeu nominal minimal |
| --- | ---: |
| Pi avec sa visserie / chape basse S5 | 2,10 mm |
| Lèvre du pied / bas du corps en rotation | 2,15 mm |
| Deux boucles d’alimentation, entre paires | 2,21 mm entre les surfaces des gaines |
| Fils mobiles F2 / carter du moteur de lacet | 2,30 mm |
| Réserve Q2 avec soudures / S1 | 3,07 mm |
| Paire Q2 → EXT / mécanisme du cou | 6,41 mm |
| Fil DHT22 / mécanisme | 5,15 mm |
| Q1 / Henge, réserve de soudure incluse | 2,75 mm |
| Pi / Servo 2040 | 9,96 mm |

Les appuis de fixation, les contacts de prise et les fils maintenus ensemble sont admis. La bascule et la réserve de jack sont espacées de 0,45 mm dans le pied. Isoler les cosses. Les sorties de prises sont des enveloppes géométriques. Le dessin indique le chemin physique des fils, avec une couleur par trajet. Se référer au marquage des cartes pour le raccordement électrique.

Les contrôles couvrent 7 824 positions de l’Atelier, dont les 20 émotions et le « oui », et une seconde série de 5 581 positions de la CAO. Le lacet est contrôlé à 81 angles de −9,84° à +9,84°. Sur les 121 relevés au repos, les quatre zones d’appui sont en contact. Elles sont toutes dégagées en fin de réveil. Les résultats à 8 mm avec un témoin nul indiquent une borne inférieure. Les deux fils d’une même paire sont séparés nominalement de 0,1 mm. Les mesures sont dans mesures.json et les axes de passage au neutre dans trajets-mm.json.
