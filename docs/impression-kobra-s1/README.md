# Reachy à chapes AliExpress K · plateaux Anycubic Kobra S1

[Télécharger les 12 projets 3MF](Reachy-AliExpress-K-plateaux-Kobra-S1.zip)

**Commencer par le plateau 01 en PLA gris.** Il permet de contrôler le lot de chapes et le premier palonnier avant d’engager les grandes pièces. Ouvrir le fichier comme **projet** dans Anycubic Slicer Next, sélectionner la bobine physique correspondant à sa couleur, puis cliquer sur **Trancher le plateau** pour afficher les parcours.

## Ordre et réglages

Les 12 projets natifs contiennent des objets séparés à 100 %, en millimètres, posés et orientés. Un seul filament est utilisé à la fois. Les couleurs choisies sont **noir pour le pied et les lunettes, blanc pour les surfaces du corps et de la tête, gris pour les pièces internes**. La jupe est blanche car sa paroi visible et ses supports électroniques forment une seule pièce. Les moyeux du commerce restent blancs.

Profil embarqué **Anycubic Kobra S1**, buse **0,4 mm**, PLA **1,75 mm**, couches **0,20 mm**, **3 parois**, **15 % de remplissage**. Les supports automatiques sont de type **normal**. Le plateau 08 imprime les deux demi-têtes ensemble. Les grandes coques des plateaux 05 à 07 sont séparées pour limiter le coût d’une reprise. Sur le plateau 11, supprimer les alternatives inutilisées dans la liste des objets avant tranchage.

| Projet 3MF | Objets | PLA tranché | Durée | Contenu |
|---|---:|---:|---:|---|
| 01-gris-essai-chapes | 4 | 12.62 g | 37m 50s | Un bras réutilisable, le témoin S3/S4, le gabarit de 85 mm et la première interface de moyeu. |
| 02-noir-pied-lunettes | 4 | 97.19 g | 2h 50m 8s | Pied raccourci de 2 mm, monture des lunettes et deux porte-verres. |
| 03-gris-mecanique | 5 | 30.97 g | 1h 14m 44s | Plateau à guides JR, support de rotation, cartouche USB-C, bride PD et bague Ø45 du haut-parleur. |
| 04-gris-cou-et-bras | 10 | 62.74 g | 3h 6m 9s | Cinq autres bras, cou avec selle, chapeau de bride, deuxième interface et deux supports d’antenne à passages JR15 et JR17. |
| 05-blanc-bas-du-corps | 1 | 139.00 g | 4h 6m 41s | Partie inférieure de la coque tournante. |
| 06-blanc-jupe | 1 | 108.75 g | 3h 43m 1s | Jupe et supports intégrés du Pi 4, de la Servo 2040 et de la bague du haut-parleur. |
| 07-blanc-coque-haute | 1 | 178.90 g | 4h 1m 29s | Partie haute du corps à bord fin. |
| 08-blanc-tete | 2 | 153.37 g | 6h 9m 48s | Demi-têtes avant et arrière K. |
| 09-blanc-toit | 1 | 24.25 g | 1h 4m 14s | Toit avec les passages du microphone. |
| 10-options-gris | 2 | 2.40 g | 6m 32s | Cassette NFC et couvercle intérieur DHT22. Supprimer du plateau la pièce inutilisée. |
| 11-options-noir-facade | 3 | 0.28 g | 1m 38s | Insert de jack si monté, ou obturateur de jack. Retirer également l’obturateur de voyant si la LED est installée. |
| 12-options-blanc-pastilles | 2 | 5.70 g | 16m 22s | Deux pastilles blanches de remplacement pour les moyeux. Imprimer seulement si les moyeux achetés ne peuvent servir avec les interfaces MG90S. |

## Contrôles en cours de montage

1. **Avant le plateau 02**, présenter le palonnier sur la première interface. Monter les chapes du lot sur le bras et le témoin. Vérifier l’inclinaison libre au serrage prévu, au moins 24° en haut et 15° en bas dans les deux sens. Le gabarit règle 85 mm de bille à bille. Si l’essai passe, conserver le premier bras, les cinq du plateau 04 complètent le jeu.
2. **Pied noir**, présenter le Henge, sa fiche et les deux porte-fusibles précâblés avant de fermer. Le pied nominal utilise la version de rehausse 19 mm, soit 2 mm de moins que le modèle 21 mm. La réserve calculée sous la fiche fixe du Henge est de 1,05 mm. Les anciennes platines amovibles de fusibles appartiennent à une autre implantation. Leur compatibilité avec les ancrages de ce pied reste à établir.
3. **Haut-parleur**, fixer la bague sur les trois plots de la jupe avec les M2 × 5 et essayer l’ensemble à sec. Les fils soudés passent dans l’ouverture Ø45 mm. Coller le rebord rigide Ø50 après vérification de la course, en laissant la membrane libre.
4. **Tête**, libérer les quatre conduits de microphone et les gorges JR15/JR17 des éventuels supports. Présenter les pièces et passer les cordons avant de serrer les petits servos. Les logements de capteurs intégrés aux coques s’impriment avec elles.

## Budget de PLA et vérification

Les neuf plateaux de base, gabarits compris, totalisent **807,79 g**, dont **604,27 g blancs**, **97,19 g noirs** et **106,33 g gris**, pour **26 h 54 min** de parcours en mode normal. Les trois plateaux facultatifs ajoutent jusqu’à **8,38 g**. Ces estimations comprennent les supports tranchés. Garder une réserve pour les essais, les purges machine et une éventuelle reprise.

Chaque 3MF a été rouvert en ligne de commande et retranché avec **Anycubic Slicer Next 2.0.0.7**. Les 36 objets des 12 projets figurent dans les parcours exportés. Sur les plateaux groupés, les contours projetés des objets sont espacés d’au moins **12 mm**. Les projets sont modifiables et n’envoient aucun ordre à l’imprimante. L’assemblage physique des chapes reste à vérifier avec le lot reçu.

Le fichier `inventaire.json` associe chaque objet à son STL source, son empreinte SHA-256 et au résultat du tranchage du plateau. Les temps et masses correspondent aux réglages embarqués. Les licences et attributions du projet accompagnent l’archive.
