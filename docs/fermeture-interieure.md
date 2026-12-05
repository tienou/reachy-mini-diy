# Dodo coque contre coque

La tête de cette variante Varshil se loge dans la coque inférieure. Le chant de la paroi épouse le dessous des joues et porte le poids. Les contacts peuvent se répartir le long du bord. Le toit conserve la reSpeaker, la caméra reste dans l’œil et les deux tiges d’antenne sont entières.

![Descente, repos coque contre coque et réveil](fermeture-interieure.png)

![Joint de la coque en dodo vu de profil, de trois quarts, de face et de dos.](joint-coque-dodo.png)

![Même vue du corps éveillé avant et après suppression de la collerette](corps-sans-collerette.png)

Sur la coupe latérale à 90°, à 3 mm sous le sommet, Pollen mesure 2,85 mm d’épaisseur radiale. La version DIY à paroi simple mesure 2,68 mm au même endroit, contre 24,25 mm avec l’ancienne tablette. Le contrôle porte sur 120 azimuts et deux profondeurs sous le bord. [Coque originale de Pollen](https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/descriptions/reachy_mini/mjcf/assets/body_top_3dprint.stl)

![Coupe de la paroi latérale à la même échelle](coupe-bord-pollen-diy.png)

**Depuis la bêta 7, réimprimer la coque, les supports et les moyeux** — la coque supérieure du corps, l’arrière de la tête les deux adaptateurs de palonnier et deux exemplaires du moyeu de Pollen. Les deux MG90S prennent place dans les logements moulés dans l’arrière de la tête. Asseoir les oreilles sur les plats et les fixer depuis l’intérieur par les deux avant-trous Ø1,64 mm de chaque logement. Vérifier la prise des vis sur les pièces imprimées avant de fermer le toit.

## Pièces à imprimer ensemble

| Ensemble | STL | Modification |
|---|---|---|
| Corps | [Coque supérieure](../corps-interieur/corps-fermeture.stl) | La paroi unique se prolonge sous les joues. Sa tranche porte le poids de la tête au repos. |
| Tête | [Arrière](../corps-interieur/tete-fermeture.stl) et [façade](../corps-interieur/facade-fermeture.stl) | Tablettes pour les attaches hautes, œillet de faisceau et passages arrondis sous la tête. Les ouvertures se voient par en dessous. |
| Cou et œil | [Cou](../corps-interieur/cou-fermeture.stl) et [support caméra](../corps-interieur/camera-fermeture.stl) | Six logements de rotule conservés. Le passage du câble et les dégagements pour les chapes sont intégrés aux pièces. L’OV4689 reste dans l’œil. |
| Électronique | [Selle Henge](../corps-interieur/selle-fermeture.stl) et [berceau du haut-parleur 5 W](../corps-interieur/berceau-fermeture.stl) | Le convertisseur se loge au-dessus de la Servo 2040. Une colonne du berceau reçoit le collier inférieur du faisceau. |
| Servo 2040 | [Platine avec passage USB dégagé](../corps-interieur/platine-servo-fermeture.stl) | L’ancien œillet central est arasé au bord du cadre. Les trous de fixation et les deux œillets pour les fils des servos gardent leur position. |

Les deux tiges se logent directement dans deux exemplaires du [moyeu tournant de Pollen](../corps-interieur/moyeu-antenne-pollen-mm.stl). Chaque moyeu s’accouple au palonnier par un adaptateur propre au MG90S [droit](../corps-interieur/porte-antenne-dos-droit.stl) ou [gauche](../corps-interieur/porte-antenne-dos-gauche.stl). Le toit à quatre micros et la platine du Pi 4 sont réutilisés. [Mesures et détail de la fixation](antennes-pollen.md).

Les STL sont en millimètres dans le repère d’assemblage. Dans le trancheur, poser chaque pièce sur le plateau après l’avoir orientée.

## Montage et câblage

1. Poser le Henge à plat sur ses deux traverses. Ses extrémités suivent l’axe avant–arrière et sa nervure inférieure se loge dans la rainure. Fixer la selle sur les deux plots existants. Passer deux colliers de 2,5 mm dans les gorges sous la selle. Placer les verrous du côté **Y négatif**, opposé à la boucle USB. L’entrée d’alimentation part vers l’arrière, la sortie vers l’avant. Le gabarit vérifié mesure 64 × 38 × 19 mm, avec une enveloppe de 70 × 16 × 20 mm pour les extrémités.
2. Visser le cou par le dessous sur les deux tablettes intérieures avec quatre vis adaptées au plastique de Ø2,5 mm. Les trous de passage mesurent 2,8 mm, les avant-trous 2,1 mm et les tablettes 3,8 mm d’épaisseur. Vérifier la longueur utile sur l’impression. Les six attaches remontent de 34 mm et reculent de 12 mm dans la tête.
3. Marquer **147 mm de longueur libre** sur le faisceau USB souple, de diamètre extérieur maximal **9 mm**. Le premier repère arrive à l’œillet du berceau du haut-parleur, le second à l’œillet de la paroi arrière de la tête. Dans le repère des STL, les centres du câble à ces points sont respectivement **(−22, 38, 81)** et **(−20, −0,8, 221) mm**. Laisser la boucle se former du côté Y positif, libre entre les deux colliers. Tête éveillée, à 120 mm de hauteur dans le repère des STL, viser le passage du centre du câble à X ≈ −25 et Y ≈ +32 mm. Placer le verrou du collier de tête du côté Y négatif. Au repère haut, poser la face arrière de la cale imprimée contre la patte et la gorge arrondie contre la gaine Ø9 mm. Aligner les deux fentes, passer le collier de 2,5 mm et le serrer juste assez pour retenir la gaine. La cale donne le déport sans écraser les câbles. Pour une gaine plus fine, adapter la cale à son diamètre. Prévoir en plus les deux queues fixes jusqu’aux prises de la caméra et de la reSpeaker. Leur longueur et le surmoulage des fiches se vérifient avec les câbles reçus.
4. La nappe de la reSpeaker reste fixée dans la tête avec son guide existant. Le faisceau USB assure le passage mobile entre la tête et le corps. Dans le trajet calculé, son axe atteint un rayon minimal de **8,25 mm**. Utiliser un câble dont le rayon de courbure dynamique autorisé est compatible. Pour un câble plus raide, revoir le trajet avant motorisation.
5. Présenter le montage à la main avant la mise sous tension. Descendre et relever la tête en observant la boucle, les chapes, les têtes de colliers et le bord porteur. Les écarts simulés dépendent du serrage et de la souplesse réelle des câbles.

## Jeux du faisceau mobile

Bornes inférieures mesurées pendant la descente, le repos et la remontée. Le contrôle utilise une gaine de 9 mm et le volume réservé à la carte reSpeaker avec XIAO. Les fixations de gaine sont des contacts de montage prévus.

| Du faisceau à la pièce | Jeu minimal garanti par le modèle |
|---|---:|
| Coque inférieure | 3,33 mm |
| Coque de tête | 3,93 mm |
| Carte reSpeaker avec XIAO | 3,33 mm |
| Nappe des micros | 3,57 mm |
| Guide de nappe | 3,26 mm |
| Henge | 3,16 mm |
| Servo 2040 | 3,43 mm |

Le bras imprimé est à plus de 6,8 mm du volume de la carte. Le passage à côté du berceau du haut-parleur, près de la fixation basse, conserve 1,02 mm. Les queues fixes et les dimensions des fiches USB restent à vérifier au montage.

## Vérification reproductible

Depuis la racine du dépôt, avec les dépendances du simulateur, SciPy, Pillow et manifold3d installées, exécuter dans cet ordre.

```sh
python corps-interieur/porte_antennes.py
python corps-interieur/fermeture.py
python simulation/fermeture_interieure.py
python simulation/verifier-fermeture.py --trace cycle-dodo.npz --image cycle-dodo.png
python corps-interieur/verifier_fermeture.py cycle-dodo.npz
python corps-interieur/verifier_joint.py cycle-dodo.npz
python corps-interieur/verifier_trajet_antennes.py cycle-dodo.npz
python corps-interieur/verifier_bord.py
python corps-interieur/verifier_butees_interieures.py
python simulation/verifier-appui.py
```

Au repos, l’enveloppe mesurée est de **155,0 × 155,0 × 237,2 mm**. Pendant deux minutes de simulation, les neuf servos sont coupés et la charge est répartie entre l’avant et l’arrière, à gauche et à droite. Ces secteurs servent à mesurer la répartition des efforts sur la coque. Pendant les 9 premiers millimètres de levée, l’écart latéral maximal mesuré est de 0,32 mm et la rotation de 0,40°. Le contrôle optique balaie 360 azimuts et sept inclinaisons entre −35° et +35°, avec les verres en place. La ligne entre les deux pièces reste visible.

La CAO contrôle séparément le rebord qui porte la tête et les parois qui doivent rester libres. La tolérance de compression numérique du chant est de 0,10 mm sous charge et lors de la décharge initiale. La boucle USB modélisée mesure 147 mm. Les vérifications numériques doivent être complétées sur les pièces imprimées pour connaître le jeu et le frottement réels.
