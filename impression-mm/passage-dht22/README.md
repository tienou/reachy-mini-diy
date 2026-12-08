# DHT22 sur le flanc avant

Imprimer la coque supérieure et le couvercle du capteur fournis dans ce ZIP. Les trois évents horizontaux de **10 × 1,2 mm** sont ouverts dans la coque, à 110 mm de hauteur. L’ancienne grille est refermée. La cassette intégrée reçoit un DHT22 nu, monté horizontalement. Les deux contre-plaques sont celles de la variante publiée avant l’étude du couvercle renforcé.

1. Passer le cordon Ø 2,4 mm dans le couvercle avant de raccorder le capteur. Le passage est rond, Ø 9,6 mm. Le modèle réserve un raccord compact aux broches. Les fiches Dupont et les modules DHT22 sur circuit imprimé demandent une vérification de leur encombrement.
2. Présenter le capteur par l’intérieur du corps, côté ajouré vers la grille extérieure, broches vers le passage du couvercle. Les butées sur les bords maintiennent le capteur et laissent sa face sensible dégagée.
3. Poser le couvercle sur les deux bossages. Utiliser deux vis autotaraudeuses Ø 2 × 6 mm à tête ronde, avant-trous Ø 1,65 mm, et serrer à la main. Le couvercle s’imprime à plat dans l’orientation du STL.
4. Suivre le [plan du cordon à l’échelle 1](plan-dht22.svg). Le trajet GPIO–DHT22 mesure **241,7 mm** entre terminaisons. Prévoir la longueur nécessaire aux raccordements en plus. Maintenir les courbes lors du montage et vérifier la position du fil sur le cycle réel.

| Jeu bord à bord en simulation | Minimum sur le cycle |
| --- | ---: |
| Fil / couvercle à l’entrée | 3,56 mm |
| Fil / coque supérieure | 3,42 mm |
| Fil / boîtiers S3 et S4 | ≥ 15,0 et 9,97 mm |
| Fil / platine | 3,24 mm |
| Fil / contre-plaque avec ou sans retenue radar | ≥ 5,35 mm |
| Fil / vis du couvercle | 4,65 mm |
| Fil / Servo 2040 équipée, borne inférieure | 3,14 mm |
| Fil / biellette mobile nº 4, borne inférieure | 3,18 mm |
| Fil / 34 autres cordons, hors départ GPIO commun | ≥ 3,33 mm |

Les sept premiers millimètres au GPIO sont une sortie de connecteur partagée dans le modèle. À l’autre extrémité le fil rejoint les broches du capteur. Les jeux de passage concernent le cordon libre. Les soudures, les tolérances du PLA et la température en fonctionnement demandent un contrôle sur le robot physique.

Les deux montages avec et sans retenue radar ont parcouru 516 poses de descente et 1 833 poses de réveil. La tête reste sur quatre zones d’appui pendant les 120 relevés en dodo, couple coupé. Au réveil elle retrouve le neutre à 0,058 mm et 0,11°. Cette qualification porte sur les MG90S avec la biellette Pollen nº 3. La documentation du dossier AliExpress précise le stade de cette autre variante.

[Emplacement en vue de dessus](position-dht22.svg) · [Trajet 3D en millimètres](fil-dht22.json) · [Résultats de simulation](mesures.json)
