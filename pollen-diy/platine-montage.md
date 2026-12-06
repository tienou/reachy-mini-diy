# Platine Henge et Servo 2040

Étude du 6 décembre 2026 pour les neuf MG90S, le Pi 4 et le haut-parleur MakerMind. Le rendu montre les solides utilisés pour les mesures.

![De gauche à droite, platine équipée et pièces du support](platine-interieure.png)

## Cotes de conception

| Pièce | Dimensions utilisées | Origine |
|---|---|---|
| MakerMind RBS15750, 5 W, 4 Ω | Ø50 × 23,8 mm. L’étude réserve le cylindre complet. La fiche donne l’encombrement extérieur. La forme du saladier et la position des cosses restent à relever. | [Fiche MakerMind](https://www.makermind.fr/p/haut-parleur-mini-50mm-4-ohm-5w) |
| Pimoroni Servo 2040, PIM613 | 62 × 42 × 12 mm avec connecteurs soudés. Quatre fixations M2,5, entraxes 56,6 × 36,6 mm. Trois groupes de six sorties le long du grand côté. | [Fiche Pimoroni](https://shop.pimoroni.com/products/servo-2040) · [Plan coté](https://cdn.shopify.com/s/files/1/0174/1800/files/servo-2040-drawing.png?v=1649088626) |
| Fiche femelle Uni/JR, modèle Muldental 71400 | 14,1 × 8,2 × 2,7 mm par boîtier. Ce modèle sert de référence pour les prises du lot de MG90S. | [Catalogue Muldental Elektronik, p. 54](https://m-el.store/public-downloads/hauptkatalog.pdf#page=54) |

Le montage utilise une sortie sur deux dans chaque banque, soit les canaux 1, 3, 5, 7, 9, 11, 13, 15 et 17 sur le plan. Cette proposition mécanique implique de reprendre l’affectation des canaux lors du câblage. Les 25 mm réservés depuis la face du circuit pour la prise et le départ de ses fils constituent une hypothèse. Les volumes USB-C et sortie de bornier sont aussi des hypothèses.

## Montage étudié

Le Henge descend au centre du corps, à 66,5 mm du dessous du pied. Deux traverses avec gorges reçoivent des colliers de 2,5 mm. La Servo 2040 se place sur chant à côté du convertisseur. Ses quatre sièges percés restent solidaires de la platine après les découpes. La contre-plaque conserve 92,6 % de son volume de départ après dégagement des connecteurs. Ce pourcentage décrit la géométrie. La tenue des fixations et du plastique reste à éprouver.

Les deux pièces mécaniques sont la [platine inférieure](pieces/platine/platine_henge_servo.stl) et la [contre-plaque supérieure](pieces/platine/contreplaque_henge_servo.stl). Les autres STL du même répertoire représentent l’électronique et les connecteurs.

## Dodo et réveil

| Contrôle sur la variante MG90S | Mesure |
|---|---|
| Emprise du robot entier, profondeur × largeur × hauteur | 178,27 × 155,00 × 229,10 mm |
| Emprise au sol en isolant les tiges d’antenne du calcul | 155,00 × 155,00 mm pour le reste du robot. Les extrémités des deux antennes dépassent à l’arrière, de 23,27 et 20,99 mm. |
| Portance directe par la coque à couple nul | Au terme des 120 s, quatre zones du chant portent. Sur les 120 relevés à 1 Hz, 100 montrent quatre zones chargées et 12 aucune au-dessus du seuil de 0,02 N. |
| Réveil avec la commande de référence | Dérive horizontale de 1,80 mm sur les 5 premiers mm, puis écart de 15,19 mm au neutre. |
| Essai distinct de levée verticale | 12,09 mm de montée pour 12 demandés. Dérive horizontale de 0,37 mm sur les 5 premiers mm. |

Le pied et les pièces de fixation intérieures tiennent dans l’empreinte prévue. La prochaine modification qui peut réduire la profondeur concerne les axes et le repli des antennes. La portance de la tête au moment de la coupure et le retour final au neutre nécessitent également une correction.

## Jeux de montage

| Éléments contrôlés avec les MG90S | Jeu minimal ou intersection sur le trajet mesuré |
|---|---|
| Cou et Henge, connectique comprise | 41,49 mm minimum. L’ancienne implantation donnait 5,52 cm³ d’intersection au repos. |
| Cou et carte Servo 2040 | 36,09 mm jusqu’à la carte, 30,87 mm jusqu’au départ des fils. |
| Fiches JR et contre-plaque | 0,60 mm à l’arrêt. L’évidement élimine les intersections précédentes. Ce jeu serré dépend des prises réellement livrées. |
| Biellettes et pièces de montage | 5,02 mm jusqu’au boîtier du Henge, 2,01 mm jusqu’à sa connectique, 1,37 mm jusqu’à la Servo 2040, 0,35 mm jusqu’à la platine inférieure. |
| Palonniers | 0,53 mm jusqu’au Henge. Un moyeu de la géométrie Pollen traverse le gabarit du circuit du Pi 4 de 388 mm³. |
| Haut-parleur | La biellette nº 3 traverse de 13,74 mm³ le cylindre réservé. La forme exacte du saladier pourrait libérer ce volume. |
| Boucle de câbles du cou | Pour 180 mm de longueur, 3,73 mm jusqu’aux tiges sur 1 341 poses. Le rayon de courbure descend à 2,88 mm pour un diamètre de faisceau estimé à 9 mm. Le passage reste à revoir. |

Le Pi empiète également de 6,58 mm³ sur la pièce tournante du corps. Les enveloppes Henge/carte, Henge/sortie de bornier et départ des fils/haut-parleur se touchent à la précision du modèle, avec des intersections allant jusqu’à 0,02 mm³. Elles n’offrent aucune marge d’assemblage. Il s’agit d’une variante d’étude. La fabrication du montage et la release Windows restent en attente.

Avec les cinq options montées, le couvercle du DHT22 empiète de 3,24 mm³ sur la contre-plaque. Le dodo, les contacts de coque et le réveil présentent les mêmes valeurs dans les deux scènes, qui partagent les mêmes paramètres d’inertie.

[Mesures complètes sans options](mesures-platine.json) · [Mesures avec les cinq capteurs facultatifs](mesures-platine-options.json)

## Reproduire les essais

Depuis la racine du dépôt, avec les dépendances indiquées dans le [modèle Pollen](README.md).

```text
python pollen-diy/platine.py
python -m mujoco.viewer --mjcf=pollen-diy/scene-platine.xml
python pollen-diy/recette.py --platine --rapport pollen-diy/mesures-platine.json
python pollen-diy/recette.py --platine --options --rapport pollen-diy/mesures-platine-options.json
```

Le code 1 indique qu’un critère mécanique échoue. Le rapport est écrit avant la sortie. Les couples sont nuls pendant les 120 s de repos testées. Les mesures de collision des composants se font sur les solides réels ou leurs enveloppes à des instants échantillonnés. La simulation dynamique garde les masses et les contacts de coque de la référence Pollen. La levée verticale utilise un retour d’angle disponible dans la simulation.
