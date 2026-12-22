# Reachy • AliExpress K • Kobra S1 • 52.6

[Télécharger les 20 projets en ZIP](https://github.com/tienou/reachy-mini-diy/releases/download/kobra-s1-52.6/Kobra-S1-AliExpress-K-52.6.zip) · [Ordre d’impression](Ordre-impression.csv) · [Comparer les montages](../)

**Cou blanc sur le plateau 04B.** Le pied L7 se monte seul. Cette édition ne contient aucun module batterie, aucune cale de batterie et aucune platine de fusible séparée. Les berceaux sont intégrés au L7.

Ouvrir chaque 3MF comme projet dans Anycubic Slicer Next. Conserver l’orientation et sélectionner la bobine indiquée avant de trancher. Les pièces ont été tranchées pour la Kobra S1 avec une buse de 0,4 mm, des couches de 0,20 mm, trois parois, 15 % de remplissage et des supports classiques. Les 3MF ne lancent aucune impression.

## Avant les grandes pièces

1. Vérifier le MG90S et les gravures avec le témoin blanc **00A**. Tester l’assise du capteur et la fiche avec le gabarit gris **00B**. Ces deux pièces ne restent pas sur le robot.
2. Essayer le premier bras **01** et la patte inférieure du DualEye **10A**. Conserver ces pièces. Le plateau **04A** apporte seulement cinq bras et **10B** seulement trois pattes.
3. Vérifier sur le palonnier réel l’entraxe des trous et l’accès à la vis centrale. La traverse d’entraînement du pivot reste à confirmer et n’est pas incluse. Tester le roulement et ses retenues à la main avant tout essai motorisé.
4. Si les essais sont concluants, ouvrir les autres projets dans l’ordre du tableau. Les plateaux 12 à 14 sont à choisir selon les accessoires montés. Les temps sont des estimations sans les changements de bobine.

**Spécificité AliExpress K.** Le plateau 01 inclut le premier bras, un témoin de chapes S3/S4 et la bague S3. Sur S3, poser la bague de 2,5 mm sur le bras, puis l’entretoise métallique, puis la bille. Seule la vis M3 traverse la bague. Confirmer les dimensions et le débattement des chapes sur les pièces reçues. Le cou K possède une selle séparée fournie sur 04B.

## Filament et temps

| Sélection | Blanc (g) | Gris (g) | Noir (g) | PLA total (g) | Temps |
|---|---:|---:|---:|---:|---:|
| 17 plateaux avec les deux gabarits et sans les options | 747,42 | 80,65 | 83,67 | 911,74 | 30 h 48 min |
| 20 plateaux avec toutes les options | 753,12 | 82,29 | 83,95 | 919,36 | 31 h 10 min |

Les 17 projets communs aux deux ZIP se reconnaissent à la colonne « Série ». Pour passer d’un montage à l’autre, changer uniquement les trois projets spécifiques. Les 17 plateaux du total sans options sont une sélection différente, qui inclut les trois projets spécifiques.

## Ordre et contenu

| Projet | Série | PLA | Masse | Durée | Pièces |
|---|---|---|---:|---:|---|
| [00A](../Gabarits/00A-blanc-essai-support-S3-S4.3mf) | Commun | Blanc | 7,76 g | 34 min | Gabarit du support double des MG90S. Vérifier les gravures avant la jupe. |
| [00B](../Gabarits/00B-gris-essai-SEN-21336.3mf) | Commun | Gris | 3,00 g | 18 min | Gabarit du logement SparkFun. Contrôler les guides, le serrage et la fiche. |
| [01](Biellettes/01-gris-essai-chapes.3mf) | AliExpress | Gris | 9,33 g | 29 min | Premier bras K, témoin et bague S3. Conserver le bras et la bague. |
| [10A](../Commun/10A-noir-DualEye-essai-grand-bas.3mf) | Commun | Noir | 0,59 g | 5 min | Patte inférieure du grand œil. Essayer seule et conserver pour le montage. |
| [02A](../Commun/02A-noir-pied-L7.3mf) | Commun | Noir | 63,57 g | 1 h 57 min | Pied principal seul, avec les deux berceaux de fusibles et trois ancrages borgnes. |
| [02B](../Commun/02B-noir-monture-DualEye.3mf) | Commun | Noir | 18,95 g | 47 min | Monture avec pont et verres de 39 et 29,5 mm pour la caméra centrale. |
| [03](../Commun/03-gris-mecanique.3mf) | Commun | Gris | 51,30 g | 1 h 59 min | Plateau de rotation, six retenues, bague du haut-parleur et deux supports d’antenne. |
| [04A](Biellettes/04A-gris-bras-K-2-6.3mf) | AliExpress | Gris | 12,21 g | 38 min | Cinq autres bras K à associer au premier bras du 01. |
| [04B](Biellettes/04B-blanc-cou-K.3mf) | AliExpress | Blanc | 35,58 g | 1 h 34 min | Cou K, selle et chapeau de bride blancs. |
| [05](../Commun/05-blanc-bas-du-corps.3mf) | Commun | Blanc | 159,93 g | 4 h 45 min | Partie tournante du corps, logement Q2. |
| [06](../Commun/06-blanc-jupe-S1-S6.3mf) | Commun | Blanc | 136,54 g | 4 h 43 min | Jupe de 160 mm avec repères légers S1 à S6 sur les supports. |
| [07](../Commun/07-blanc-coque-haute.3mf) | Commun | Blanc | 183,45 g | 4 h 13 min | Coque haute avec les appuis du LTR-303. |
| [08A](../Commun/08A-blanc-facade.3mf) | Commun | Blanc | 100,54 g | 3 h 13 min | Façade blanche, ouverture centrale pour la caméra. |
| [08B](../Commun/08B-blanc-dos-SEN-21336.3mf) | Commun | Blanc | 99,37 g | 4 h 06 min | Dos de tête avec support SparkFun intégré. |
| [09](../Commun/09-blanc-toit-micros.3mf) | Commun | Blanc | 24,25 g | 1 h 04 min | Toit pour la reSpeaker Circular-4. |
| [10B](../Commun/10B-noir-DualEye-3-pattes.3mf) | Commun | Noir | 0,56 g | 3 min | Les trois autres pattes du DualEye à deux écrans. |
| [11](../Commun/11-gris-camera-accessoires.3mf) | Commun | Gris | 4,81 g | 18 min | Platine caméra, deux interfaces d’antenne, bride et cartouche USB-C. |
| [12](../Options/12-noir-prises.3mf) | Option commune | Noir | 0,28 g | 2 min | Insert et obturateur du jack, obturateur du voyant. Sélectionner les pièces utiles. |
| [13](../Options/13-blanc-pastilles.3mf) | Option commune | Blanc | 5,70 g | 16 min | Deux pastilles à imprimer seulement si les moyeux achetés ne les remplacent pas. |
| [14](../Options/14-gris-DHT22.3mf) | Option commune | Gris | 1,64 g | 4 min | Couvercle du DHT22. |

## Montage

- **Pied L7** • [Montage et colliers](../Guides/Pied/Montage-L7.md). Les inserts de la future extension peuvent attendre. Ne pas ajouter les platines de l’ancien plateau 15.
- **Tête** • [Support SparkFun Micro](../Guides/SparkFun/Montage.md). Pour cette édition, le coupon s’appelle **00B** et le dos intégré **08B**. Monter la SEN-21336 avant le MG90S droit. Les anciennes brides et les dos GY-521 ou GY-601N1 sont remplacés.
- **Yeux** • [DualEye avec verres](../Guides/DualEye/Montage-et-essais.md). Les anciens numéros 01, 02 et 03 du guide DualEye désignent ici **10A**, **10B** et **02B**. Le support de caméra est sur 11. Les quatre pattes et la monture sont noires.
- **Assemblage** • Panneaux extérieurs blancs, cou, selle et chapeau blancs, bras et pièces mécaniques gris. En 12, choisir l’insert ou l’obturateur de jack. Retirer le bouchon de voyant si la LED est installée. Les pastilles du 13 sont facultatives si les moyeux sont fournis.

## Contrôles effectués

Les projets ont été rouverts et tranchés avec Anycubic Slicer Next. Les volumes, sommets, positions, quantités et couleurs ont été comparés aux fichiers source. Au plus 0,001 mm d’écart entre les sommets après rotation et centrage. Le trancheur peut supprimer des triangles dégénérés ou minuscules. Les écarts de volume et le nombre de triangles modifiés figurent dans [l’inventaire](inventaire.json). Les cotes sur les pièces imprimées et le fonctionnement du robot réel restent à contrôler. Les schémas de montage illustrent les pièces et non le choix des couleurs.

![Plateaux en vue de dessus](Plateaux.png)
