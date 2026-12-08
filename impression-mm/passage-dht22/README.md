# DHT22 sur le flanc avant

Imprimer la coque supérieure et le couvercle du capteur fournis dans ce ZIP. Les trois évents horizontaux de **10 × 1,2 mm** sont ouverts dans la coque, à 110 mm de hauteur. L’ancienne grille est refermée. La cassette intégrée reçoit un DHT22 nu, monté horizontalement. Les deux contre-plaques sont celles de la variante publiée avant l’étude du couvercle renforcé.

1. Passer le cordon Ø 2,4 mm dans le couvercle avant de raccorder le capteur. Le passage est rond, Ø 9,6 mm. Le modèle réserve un raccord compact aux broches. Les fiches Dupont et les modules DHT22 sur circuit imprimé demandent une vérification de leur encombrement.
2. Présenter le capteur par l’intérieur du corps, côté ajouré vers la grille extérieure, broches vers le passage du couvercle. Les butées sur les bords maintiennent le capteur et laissent sa face sensible dégagée.
3. Poser le couvercle sur les deux bossages. Utiliser deux vis autotaraudeuses Ø 2 × 6 mm à tête ronde, avant-trous Ø 1,65 mm, et serrer à la main. Le couvercle s’imprime à plat dans l’orientation du STL.
4. Suivre le [plan du cordon à l’échelle 1](plan-dht22.svg). Le trajet GPIO–DHT22 mesure **230,9 mm** entre terminaisons. Prévoir la longueur nécessaire aux raccordements en plus. Maintenir les courbes lors du montage et vérifier la position du fil sur le cycle réel.

| Jeu bord à bord en simulation | Minimum sur le cycle |
| --- | ---: |
| Fil / couvercle à l’entrée | 3,56 mm |
| Fil / coque supérieure | 3,42 mm |
| Fil / boîtiers S3 et S4 | ≥ 15,0 et 9,97 mm |
| Fil / platine | 3,24 mm |
| Fil / contre-plaque avec ou sans retenue radar | ≥ 5,35 mm |
| Fil / vis du couvercle | 4,65 mm |
| Fil / Servo 2040 équipée, borne inférieure | 3,14 mm |
| Fil / chape AliExpress Ø10 la plus proche à la descente | ≥ 3,368 mm (S4) |
| Fil / chape AliExpress Ø10 la plus proche au réveil | ≥ 3,846 mm (S5) |
| Fil / 34 autres cordons, hors départ GPIO commun | ≥ 3,33 mm |

Les sept premiers millimètres au GPIO sont une sortie de connecteur partagée dans le modèle. À l’autre extrémité le fil rejoint les broches du capteur. Les jeux de passage concernent le cordon libre. Les soudures, les tolérances du PLA et la température en fonctionnement demandent un contrôle sur le robot physique.

| Jeu fil / biellette, en mm | Descente et pose | Réveil |
| --- | ---: | ---: |
| Chape AliExpress Ø10 en S4 | ≥ 3,36 | ≥ 5,66 |
| Chape AliExpress Ø10 en S5 | ≥ 3,38 | ≥ 3,84 |
| Biellette Pollen en S4 | ≥ 4,23 | ≥ 5,81 |
| Biellette Pollen en S5 | ≥ 5,63 | ≥ 5,85 |

### Montage commun

Le capteur et le GPIO restent à leurs emplacements. Suivre la courbe à l’échelle pour éloigner le fil des branches S4 et S5. Avec le radar LD2450, suivre aussi le [plan à l’échelle de son cordon Ø3 mm](plan-radar.svg) jusqu’au clip existant. Les 32 pièces communes restent utilisables.

Sur le fil du radar seul, deux jeux préexistants restent inférieurs à 3 mm sur le trajet complet. Le minimum côté coque inférieure reste à 1,16 mm et celui côté coupure générale passe de 1,849 à 1,854 mm. Le clip conserve sa position et son orientation.

Les contre-plaques standard et radar ont chacune parcouru 516 poses de descente et 1 833 poses de réveil. La tête porte sur quatre zones pendant les 120 relevés à une seconde d’intervalle, couple coupé. Le réveil se termine à 0,058 mm et 0,11° du neutre. Le [contrôle des chapes AliExpress](../biellettes-aliexpress/README.md) utilise les mêmes mouvements. Le cycle ultérieur avec six biellettes Pollen et leurs adaptateurs mesure au moins 3,10 mm entre S4 et le fil du capteur. [Mesures et obstacles restants pour le lot Pollen](../../pollen-diy/etudes/bras-s3/lot-six/README.md)

[Emplacement du capteur](position-dht22.svg) · [Trajet 3D du DHT22](fil-dht22.json) · [Mesures détaillées](mesures.json)
