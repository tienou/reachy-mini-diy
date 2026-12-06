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

Le Pi 4 est retourné, composants vers le bas. Le centre de son circuit passe de 36,5 à 49,7 mm du dessous du pied. Le haut-parleur monte de 3,82 mm et s’incline d’environ 27° par rapport à l’horizontale. Les centres du Henge et de la Servo 2040 sont respectivement à 64,60 et 74,21 mm. La Servo 2040 monte de 8,01 mm et bascule pour laisser passer les prises du Pi. Toutes les cotes correspondent au même pied bas.

Six nervures relient les traverses du Henge et le cadre de la Servo 2040 à la platine. Deux ponts passent au-dessus des connecteurs pour réunir les trois branches de la contre-plaque. Après export, chaque STL est un solide connexe et les quatre avant-trous de la Servo 2040 sont libres. La contre-plaque conserve 92,5 % de la matière de la pièce Pollen. La résistance mécanique, la fixation définitive du Pi et la retenue sur le bord réel du haut-parleur restent à qualifier.

Les deux pièces mécaniques sont la [platine inférieure](pieces/platine/platine_henge_servo.stl) et la [contre-plaque supérieure](pieces/platine/contreplaque_henge_servo.stl). Les autres STL du même répertoire représentent l’électronique et les connecteurs.

## Trois jeux contrôlés sur le cycle MG90S

| Éléments, prises incluses pour le Pi et le Henge | Précédente implantation | Nouvelle implantation |
|---|---:|---:|
| Pi 4 et moyeux | Intersection de 388 mm³ | 3,901 mm |
| Haut-parleur et biellette nº 3 | Intersection de 13,74 mm³ | 3,920 mm |
| Henge et palonniers | 0,53 mm | 3,530 mm |

Les nouveaux minima portent sur 1 341 poses enregistrées, incluant la levée verticale. Le cycle utilise la limite d’effort des MG90S. Les surfaces de calcul des moyeux et palonniers viennent encore de la CAO Pollen. Ces jeux devront être revérifiés sur les adaptateurs MG90S définitifs, avec les câbles et les cosses montés. Les valeurs précédentes proviennent de la [première étude de la platine](https://github.com/tienou/reachy-mini-diy/blob/e1150ae/pollen-diy/platine-montage.md).

## Dodo et réveil

| Contrôle sur la variante MG90S | Mesure |
|---|---|
| Emprise du robot entier, profondeur × largeur × hauteur | 178,27 × 155,00 × 229,10 mm |
| Emprise au sol en isolant les tiges d’antenne du calcul | 155,00 × 155,00 mm pour le reste du robot. Les extrémités des deux antennes dépassent à l’arrière, de 23,27 et 20,99 mm. |
| Portance directe par la coque à couple nul | Au terme des 120 s, quatre zones du chant portent. Sur les 120 relevés à 1 Hz, 100 montrent quatre zones chargées et 12 aucune au-dessus du seuil de 0,02 N. |
| Réveil avec la commande de référence | Dérive horizontale de 1,80 mm sur les 5 premiers mm, puis écart de 15,19 mm au neutre. |
| Essai distinct de levée verticale | 12,09 mm de montée pour 12 demandés. Dérive horizontale de 0,37 mm sur les 5 premiers mm. |

Le pied et les pièces de fixation intérieures tiennent dans l’empreinte prévue. La prochaine modification qui peut réduire la profondeur concerne les axes et le repli des antennes. La portance de la tête au moment de la coupure et le retour final au neutre nécessitent également une correction.

## Marges restantes et passage des câbles

| Paire de pièces | Jeu minimal sur les 119 poses du contrôle général MG90S |
|---|---:|
| Fiche USB de la Servo 2040 et biellette nº 4 | 1,154 mm |
| Haut-parleur et biellette nº 6 | 1,234 mm |
| Haut-parleur et cou mobile | 1,345 mm |
| Connectique Henge et biellette nº 2 | 1,525 mm |
| USB-C du Pi et biellette nº 2 | 1,538 mm |

Le trajet proposé pour le faisceau du cou réserve 160,73 mm de longueur libre pour un diamètre de 9 mm. Sur 1 341 poses, il passe à 3,26 mm des biellettes et à 13,11 mm au moins des composants électroniques contrôlés. Le rayon minimal de sa courbe centrale atteint 7,82 mm. La souplesse admissible dépendra du câble choisi.

**Le passage dans le cou reste à reprendre avant impression.** Sur 85 poses, des sommets de la surface du cou pénètrent de 4,44 mm dans l’enveloppe du faisceau. L’étude détecte aussi un conflit avec les parois avant et arrière de la tête. Le trajet est virtuel. Le guide inférieur devra être dessiné après résolution de ces contacts. La nappe courte de la Flex dans la tête est un élément distinct.

Avec les cinq options montées, le couvercle DHT22 passe à 0,74 mm de la contre-plaque évidée. Les scènes partagent les mêmes inerties de référence. Les résultats d’effort et de stabilité restent à confirmer après mesure du matériel monté.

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
