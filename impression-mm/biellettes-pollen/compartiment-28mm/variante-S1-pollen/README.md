# Un bras commun aux six MG90S

> **[Biellettes Pollen sur MG90S — montage non fonctionnel](../../../BIELLETTES-POLLEN-NON-FONCTIONNEL.md).** Les pièces spécifiques sont réservées à l’étude. Ne pas les commander ni les imprimer pour assembler le robot.

L’étude utilisait **six exemplaires identiques** du [bras commun S1 à S6, entraxe 40 mm](../bras-commun-S1-S6-40mm.stl) en millimètres, à 100 %. Cette variante utilise le compartiment de 28 mm et les six biellettes Pollen de 85 mm entre centres.

![Bras Pollen et bras DIY à la même échelle](comparaison-pollen-S1.png)

## Fixation et visserie

1. Sur chaque MG90S, monter un palonnier double court de 1,7 mm d’épaisseur, avec des trous à ±5,5 mm du centre. Le modèle prévoit 15,9 mm de longueur totale pour les ailes. Vérifier les palonniers du lot, en particulier si S3 avait été préparé avec les trous à ±9 mm.
2. Aligner les deux vis fraisées M2 sur les trous du bras. Leur ligne forme un angle de **37°** avec la direction servo–rotule. L’angle est intégré aux perçages de la pièce. Caler chaque palonnier sur le servo au neutre et vérifier la course à la main.
3. Insérer un écrou M3 ordinaire de 2,4 mm dans le siège sous chaque bras. Sur S1, S2, S4, S5 et S6, passer une vis fraisée M3 × 14 mm depuis la rotule.
4. Sur **S3 seulement**, poser une **entretoise métallique lisse de 2,5 mm, Ø intérieur 3,2 mm et Ø extérieur 5 mm** entre le bras et la face plane de la bille intérieure. L’œil extérieur de la biellette doit pouvoir pivoter librement. Utiliser une vis fraisée **M3 × 18 mm**, longueur tête comprise. Le modèle donne 1,75 mm de dépassement sous l’écrou.
5. Avant mise sous tension, articuler S3 à la main avec sa vis et son entretoise. Contrôler que l’œil pivote sans toucher la tête de vis. Le débattement réel dépend du profil de la tête de vis, des rotules, du serrage et de l’impression.

![Coupe de l’articulation S3 avec sa vis, son entretoise et sa biellette](coupe-S3.png)

## Raccord du moyeu

À 7 mm de l’axe du servo et à 2,7 mm du plan médian, l’épaisseur passe de **2,30 à 3,20 mm**. La section de matière passe de 26,12 à **35,47 mm²**. Sur le MP01062 de Pollen, elle mesure 35,98 mm² à cette même coupe. Le siège de rotule est abaissé de 0,30 mm sur les six pièces. Sur S3, l’entretoise avance la bille de 2,20 mm suivant l’axe de la vis par rapport au montage précédent. L’entraxe du bras reste de 40 mm.

![Coupes mesurées du raccord de 2,3 mm et de celui de 3,2 mm](raccord-renforce.png)

## Essais avec six bras communs

Les valeurs ci-dessous sont les bornes inférieures du jeu sur les poses simulées de chaque phase.

| Pièces en regard | Descente | Dodo | Réveil |
|---|---:|---:|---:|
| Bras imprimé S3 et œil de sa biellette | 3,40 mm | 3,40 mm | 3,30 mm |
| Entretoise S3 et œil mobile | 1,80 mm | 1,80 mm | 1,40 mm |
| Vis fraisée S3 et œil mobile | 1,00 mm | 1,00 mm | 0,60 mm |
| Bras équipé S1 et branche S2, hors tiges | 4,270 mm | 4,274 mm | 4,279 mm |
| Fil DHT22 et pièces du robot | 3,387 mm | 3,387 mm | 3,387 mm |

La tête conserve ses quatre zones d’appui sur la coque aux 120 relevés à une seconde d’intervalle, couple des servos coupé. Au réveil elle revient à 0,063 mm et 0,113° du neutre. L’encombrement en dodo avec les antennes entières atteint 155,00 mm de large, 200,66 mm de profondeur et 253,61 mm de haut.

Les tiges articulées des paires S1/S2, S3/S4 et S5/S6 gardent au moins 1,95 mm entre elles dans ce cycle. Les mesures portent sur la géométrie nominale. La tenue en fatigue du PLA reste à vérifier sur le robot. [Mesures détaillées et empreinte du STL](mesures.json).

Le [modèle de référence Pollen](../../../../pollen-diy/reachy_pollen_reference.xml) instancie six fois le bras MP01062 et six fois la même biellette. Géométrie du bras DIY adaptée au MG90S. [Attributions du matériel](../../../../NOTICE).
