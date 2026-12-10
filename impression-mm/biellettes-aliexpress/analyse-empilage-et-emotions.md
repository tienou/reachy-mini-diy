# Six chapes inférieures et six chapes supérieures AliExpress K M3

**Montage expérimental. Impression des six bras et découpe des six tiges à différer.** L’essai utilise le pied rehaussé de 21 mm, le Henge dans le pied, la jupe actuelle à languettes courtes, le Pi 4, la Servo 2040 et le haut-parleur MakerMind. Les six bras ont 40 mm d’entraxe et les six biellettes 85 mm entre centres.

## Trois montages simulés

Les valeurs ci-dessous sont les bornes inférieures du jeu sur les poses vérifiées, avec la marge géométrique de 0,03 mm du calcul. Les douze chapes sont modélisées par des cylindres Ø10 × 15 mm. Le centre de la rotule est situé à 5 mm de l’extrémité. La longueur de 15 mm, l’alésage de 3 mm et le filetage M3 correspondent à la variante K du vendeur. Le profil de l’œil, son épaisseur, la largeur de la bille et son débattement restent à mesurer.

| Montage | Poses | Minimum chape–bras | Minimum entre chapes de branches différentes |
|---|---:|---|---|
| Bras de référence historique | 5 470 | Contact confirmé sur S1, S2, S4, S5 et S6 | 0,30 mm, en haut de S3 et S4 au réveil |
| Bras de la bêta 35, recul de 1,25 mm et centres de bille de ce montage | 5 450 | 0,68 mm, S1 au réveil | 0,30 mm, en haut de S3 et S4 au réveil |
| Bras d’essai AliExpress, recul de 2 mm | 5 470 | 0,60 mm, S4 à la descente | 0,30 mm, en haut de S3 et S4 au réveil |

Les 1 527 poses du répertoire d’émotions et du geste « oui » sont comprises dans chaque ligne. Les consignes conservent leur amplitude. En dodo, la tête garde ses quatre zones d’appui pendant 120 s sans couple. Pour le bras d’essai de 2 mm, l’écart au neutre après le réveil est de 0,063 mm et 0,113°. Le modèle conserve les inerties de référence. Ces résultats décrivent la cinématique simulée.

## Points de contrôle sur le bras d’essai de 2 mm

- Au réveil, les deux yeux supérieurs S3 et S4 passent à **0,33 mm mesuré**. Le minimum côté bas est sur S4 à la descente, avec **0,63 mm mesuré** entre l’œil et le bras.
- Dans le répertoire d’expressions, les chapes supérieures S5 et S6 passent à **0,48 mm** de jeu prudent sur une pose commune à « Curiosité » et « Réflexion ». Le minimum chape–bras y est **1,05 mm**, sur S4 pendant « Oui ».
- Le passage entre le bras S2 et la jupe descend à **2,95 mm** en dodo. Le fil du DHT22, le Pi 4 et la Servo 2040 restent au-dessus de 3 mm vis-à-vis des bras et des segments de bielle contrôlés. Le minimum prudent bras–MakerMind est de **3,05 mm** sur S3 pendant le hochement.
- Sensibilité à la largeur supposée, aux deux poses critiques du Ø10 mm. Pour des enveloppes cylindriques de Ø9 mm, les distances mesurées passent à **1,12 mm** côté bras S4 et **1,19 mm** en haut de S3–S4. Avec Ø8 mm elles atteignent **1,61 mm** et **2,05 mm**. Une chape aplatie peut donner une distance différente à diamètre extérieur égal.

Les cales et vis propres aux chapes K, les débattements réels, la flexion et les tolérances restent à qualifier. Avant de modifier les bras, relever sur une chape réelle la largeur et l’épaisseur de l’œil, la largeur de la bille entre les faces d’appui et l’angle libre avec une vis M3. Pour la coupe des tiges, mesurer aussi la distance centre de bille–entrée du taraudage et la profondeur filetée utilisable. Le gabarit d’entraxe permet de commencer avec une seule biellette.

Pour reproduire les résultats après la [génération des fixations](../../pollen-diy/etudes/henge-sous-roulement/rotation-dans-alesage/flanc-moteur/fixations/), lancer le script avec les arguments `0`, `1.25` puis `2`. Le dossier `build/analyse-chapes-K` reçoit le cycle, les poses, les minima par phase et l’essai de sensibilité.

[Script des trois simulations](../../pollen-diy/etudes/henge-sous-roulement/rotation-dans-alesage/flanc-moteur/fixations/analyse_chapes_k.py) · [STL du bras d’essai](essai-2mm/) · [Dessin du vendeur et méthode de mesure](README.md)
