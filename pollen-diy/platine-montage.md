# Platine Henge et Servo 2040

Le [contrôle du repli et des gestes](repli-dodo.md) décrit le déplacement ultérieur du haut-parleur et les jeux de la révision actuelle. L’illustration ci-dessous documente la première implantation.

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

Les deux pièces mécaniques sont la [platine inférieure](pieces/platine/platine_henge_servo.stl) et la [contre-plaque supérieure](pieces/platine/contreplaque_henge_servo.stl). Le cou modifié se trouve dans le même répertoire, à côté des gabarits d’électronique et des connecteurs.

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

## Faisceau du cou et câblage NFC

Le montage actuel utilise le [cou avec selle intégrée, le chapeau et le réglage tête haute](bride-reglage.md). Les mesures ci-dessous décrivent la première boucle oblique, avant la pose de la bride.

![Cou en position dodo et tête ouverte avec le lecteur, le coaxial et la branche Grove](passage-cou-nfc.png)

Le [cou modifié](pieces/platine/cou_passage_faisceau.stl) ménage un passage oblique côté intérieur. L’outil de découpe fait Ø18 mm. Le cou reste en une pièce et conserve 94,2 % de son volume initial. Le bord de la découpe passe à 11,95 mm du centre de la rotule la plus proche. Les six attaches de biellettes et les coques avant et arrière gardent leurs positions. La tenue de la section découpée reste à vérifier sur la pièce imprimée.

| Boucle commune en mouvement, enveloppe totale Ø9 mm | Jeu garanti sur les 1 341 poses MG90S échantillonnées |
|---|---:|
| Paroi du cou | ≥ 3,86 mm |
| Coque avant de la tête | ≥ 4,27 mm |
| Coque arrière de la tête | ≥ 4,50 mm |
| Biellette la plus proche, nº 2, STL de la liaison | ≥ 3,62 mm |
| Nappe de la reSpeaker dans la tête | ≥ 3,53 mm |

**Montage du faisceau.** Réserver environ **184 mm libres** sur le tronçon étudié, entre les reprises du corps et de la tête. Cette cote exclut les autres longueurs jusqu’aux connecteurs. L’entrée du passage et le chemin jusqu’à la jonction sont cotés en millimètres dans [le plan de passage](passage_cou.py). La réserve mobile se déploie dans le corps. Le plus petit rayon de la ligne centrale vaut **8,75 mm** sur le cycle. La forme suppose des reprises maintenues dans les positions modélisées. Leur fixation définitive, le diamètre du toron assemblé avec les fils facultatifs et le rayon accepté par les câbles réels restent à essayer.

**Option NFC.** L’antenne et le lecteur Grove PN532 se trouvent tous deux dans la tête. Le coaxial Ø2 mm contourne la caméra jusqu’au lecteur et reste solidaire de la tête. La liaison Grove Ø4 mm rejoint le faisceau Ø9 mm au-dessus du cou pour descendre vers le Pi. Sa tangente à la jonction s’écarte de celle du faisceau de **0,249° au maximum**. L’enveloppe Ø9 mm représente le toron complet, fils Grove compris.

| Tronçon dans la tête, fiches modélisées | Longueur suivant l’axe | Jeux sur les STL |
|---|---:|---|
| Antenne → lecteur, coaxial | 87,03 mm | 3,50 mm avec la coque, 3,52 mm avec le toit, 4,13 mm avec la caméra et 11,03 mm avec la nappe |
| Lecteur → jonction du cou, Grove | 44,22 mm | 4,10 mm avec la coque, 4,96 mm avec la nappe et 9,85 mm avec la caméra |

La [cassette NFC](pieces/platine-options/cassette_nfc.stl) est une pièce à imprimer. Les autres STL du sous-dossier représentent l’antenne et les câbles. Les rayons minimaux du coaxial et du Grove suivent respectivement des courbes de 5,26 et 7,90 mm. La plaque d’antenne, fixée sous le toit pour la lecture du badge, en est séparée de **1,11 mm**. Vérifier la longueur utile du coaxial fourni, ses embouts et la lecture d’un badge à travers le plastique avant de coller la plaque.

Le contrôle compare la boucle aux huit parois et aux maillages des six biellettes, des rotules et des palonniers. Les bornes inférieures déduisent la section du câble et les erreurs d’échantillonnage spatial. Les instants intermédiaires, le comportement élastique du câble et les tolérances d’impression restent hors de l’essai. Les jeux du câblage NFC utilisent les solides STL rechargés et excluent uniquement le raccord avec la prise correspondante. Sur la trajectoire des actionneurs Pollen de référence, différente de celle des MG90S, la borne devant la coque avant descend à 2,07 mm.

## Ce que montre le montage Pollen

Dans le guide Wireless, la contre-plaque du corps (« Tricap ») répartit les fils entre les ouvertures A, B et C. Les câbles moteurs de 200 mm passent par C puis B. La rallonge USB passe en premier par A et B, suivie de l’alimentation et du câble moteur de 300 mm. Le câble du haut-parleur utilise seulement B. Les images montrent des cheminements distincts. [Étape 20](https://huggingface.co/spaces/pollen-robotics/Reachy_Mini_Assembly_Guide/resolve/main/assets/step20.jpg) · [Étape 22](https://huggingface.co/spaces/pollen-robotics/Reachy_Mini_Assembly_Guide/resolve/main/assets/step22.jpg)

Entre le corps et la tête, les fils montent entre les biellettes et traversent l’ouverture sous la tête. Pollen demande d’éviter tout enroulement autour des biellettes, puis de lever la tête au plus haut avant de fixer la rallonge USB avec une bride à deux vis. Ce réglage donne sa longueur libre au câble en extension. Les STL décrivent les pièces rigides. Le guide de montage montre le trajet souple et son bridage. [Étape 26, dessous de tête](https://huggingface.co/spaces/pollen-robotics/Reachy_Mini_Assembly_Guide/resolve/main/assets/step26.jpg) · [Étape 42, réglage tête haute](https://huggingface.co/spaces/pollen-robotics/Reachy_Mini_Assembly_Guide/resolve/main/assets/step42.jpg) · [CAO Pollen utilisée](https://github.com/pollen-robotics/reachy_mini/tree/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/descriptions/reachy_mini/mjcf)

**Comparaison numérique.** Dans le cou Pollen d’origine, un cylindre Ø9 mm centré sur l’axe Z du repère de tête, de Z = −5 à +27 mm, laisse **3,925 mm** au cou. En faisant suivre à ce même gabarit les 1 341 poses de notre tête, le jeu avec notre haut-parleur descend à **1,601 mm**. En prolongeant l’extrémité basse jusqu’à −20 mm, le cylindre traverse le gabarit du haut-parleur. C’est un essai d’entrée rectiligne. Il ne reconstitue pas la trajectoire des fils souples de Pollen et n’exclut pas d’autres entrées courbes par l’ouverture native.

Le kit NFC officiel se branche en USB à l’intérieur de la tête. Notre PN532 utilise une liaison Grove qui redescend vers le Pi dans la gaine commune. [Montage NFC Wireless et Lite chez Pollen](https://github.com/pollen-robotics/reachy_mini/blob/main/docs/source/accessories/nfc_hats.md#installation)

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
