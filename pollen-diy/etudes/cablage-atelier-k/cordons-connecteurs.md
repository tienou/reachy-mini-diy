# Du connecteur Servo 2040 à l'autre extrémité

Le montage AliExpress K utilise les dix trajets du dossier `pollen-diy/pieces/atelier-k`. Dans l’Atelier, choisir « Servo 2040 · 9 JR + USB jusqu’aux connecteurs ». Chaque liaison peut être isolée. Les fils JR des MG90S aboutissent au carter du moteur. La position de leur sortie est une hypothèse. La vue ne représente pas de raccord de rallonge intermédiaire.

## Mesures sur le mécanisme mobile

Le calcul utilise les faces des rubans JR de 2,05 × 7,25 mm et un câble USB de diamètre 5,35 mm. Sur le torse, les distances sont mesurées aux triangles des pièces et aux surfaces des vis, rondelles et rotules. Le cycle contient 5 581 poses, avec descente, repos, réveil et vingt émotions. Le plafond de recherche de 8 mm est affiché comme une borne. Les tronçons initiaux de JR1 à JR13 gardent leur contrôle précédent. Les virages USB, JR15 et JR17 ont été repris en amont des 32 mm.

| Liaison | Plus petit jeu calculé dans le torse sur les nouveaux tronçons |
|---|---:|
| JR1 → S1 | 5,06 mm |
| JR3 → S2 | 5,30 mm |
| JR5 → S3 | 5,68 mm |
| JR7 → S4 | 3,45 mm |
| JR9 → S5 | 4,81 mm |
| JR11 → S6 | ≥ 8,00 mm |
| JR13 → reprise du guide de lacet | 5,03 mm |
| JR15 → reprise du cou | 5,54 mm |
| JR17 → reprise du cou | 3,63 mm |
| USB → départ de fiche USB-A du Raspberry Pi 4 | 3,66 mm |

La boucle JR13 dans le plateau conserve l’enveloppe Ø2,8 mm du guide de lacet. Sa distance minimale mesurée au roulement atteint 3,63 mm sur la plage de lacet du cycle, de −9,84° à +9,84°, par pas maximal de 0,25°. Ce résultat dépend du diamètre effectif du faisceau dans le guide.

## Montage dans la tête

Les deux fils d’antenne suivent la gaine mobile de 9 mm entre torse et tête. Dans la tête, les minima calculés par rapport aux pièces mobiles atteignent au moins 8 mm. Dans le modèle de référence, JR15 et JR17 touchent leurs supports imprimés. L’Atelier signale ce point sur les deux liaisons.

### Sorties des MG90S d’antenne

TowerPro indique un boîtier de 22,8 × 12,2 × 28,5 mm et un cordon de 25 cm. Sa fiche ne cote ni le centre du passage, ni la largeur de la découpe, ni le manchon. Une comparaison de quatre lots de MG90S situe le passage sur la petite face la plus proche de l’axe et relève des variations de position. [Fiche constructeur TowerPro](https://towerpro.com.tw/product/mg90s-3/) · [Comparaison des carters et des sorties de fils](https://newscrewdriver.com/2020/12/26/notes-on-micro-servo-enclosure/)

L’essai déplace les terminaisons sur cette petite face. Le ruban conserve sa section de 2,05 × 7,25 mm. On fait varier le trajet et l’orientation du plat dans le virage. Les points et les normales de chaque section sont dans [l’essai de routage](essai-sorties-mg90s.json), en millimètres dans le repère monde au neutre utilisé pour la tête. Les centres des sorties restent des hypothèses à mesurer sur le lot.

| Jeu fixe dans la variante essayée | JR15 gauche | JR17 droite |
|---|---:|---:|
| Support imprimé du MG90S | Contact | Contact |
| Coque arrière de tête | 2,93 mm | 1,60 mm |
| Nappe reSpeaker | 3,88 mm | 1,73 mm |
| Carte XIAO | 3,01 mm | 2,24 mm |

Une découpe d’essai, obtenue en élargissant chaque tronçon du ruban avec une sphère de rayon 3,35 mm à 20 segments, sépare le support gauche en deux volumes de 3 474 et 150 mm³ environ. Elle laisse le support droit d’un seul tenant mais le point critique de la nappe subsiste. Les supports imprimables restent à qualifier. Pour dimensionner le passage définitif, relever le centre de sortie depuis le fond du boîtier et depuis un bord latéral de cette petite face, puis la largeur et l’épaisseur du manchon. La photo d’un servo du lot, vue de face avec une règle dans le plan de la sortie, permet de vérifier le côté et de donner un premier ordre de grandeur. [Distances et cycle de la variante](controle-essai-sorties-mg90s.json)

### Virage de JR1 contre la Servo 2040

Le ruban contourne la carte avec **3,29 mm** au point le plus proche, contre 0,04 mm sur le trajet précédent. Le maillage de l’Atelier et le contrôle mécanique utilisent les mêmes normales de section. Les faces de tronçons non consécutifs du nouveau ruban ont aussi été contrôlées pour exclure un croisement de JR1 avec lui-même. Sur les prolongements, JR1 reste à 5,06 mm de l’adaptateur S1 en descente, 6,18 mm au repos et au réveil, 7,84 mm sur les vingt expressions de l’Atelier. Dans la séquence distincte « non − », le jeu avec le moteur de lacet est de 7,82 mm. Le contrôle porte sur le routage nominal dans la CAO.

[Détail dans le torse](controle-prolongements.json) · [Détail dans la tête](controle-prolongements-tete.json) · [Boucle de lacet](controle-boucle-jr13-k.json)


Le contrôle supplémentaire de la gaine de 9 mm a rejoué les 5 581 poses avec les huit liaisons indépendantes en place. La longueur libre de 167 mm convient à toutes ces poses. La borne inférieure atteint 3,92 mm avec le cou, hors selle de maintien où le contact est prévu. Dans le rendu, les deux voies d’antenne conservent 2,34 mm entre leurs axes sur les 2 704 images sources des mouvements.

[Contrôle de la gaine](controle-gaine-avec-cordons.json)
