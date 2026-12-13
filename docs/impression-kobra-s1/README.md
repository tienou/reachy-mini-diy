# Reachy Mini DIY • Kobra S1 • Bêta 52 • AliExpress K

**[Télécharger les 15 projets 3MF en ZIP](https://github.com/tienou/reachy-mini-diy/releases/download/v0.1.0-beta.52/Reachy-AliExpress-K-plateaux-Kobra-S1.zip)** · [Inventaire et empreintes SHA-256](plateaux/inventaire.json)

**Commencez par le [plateau 01](plateaux/01-gris-essai-chapes.3mf?raw=true)** (9,35 g de PLA, environ 29 min). Vérifiez sur ce premier bras que les chapes du lot se montent librement et que la visserie laisse pivoter les articulations avant de lancer les grandes coques. Le montage AliExpress K reste expérimental.

Ouvrez le fichier 3MF comme **projet** dans Anycubic Slicer Next. Conservez le profil embarqué, associez la bonne bobine et choisissez **Trancher le plateau**. Les objets sont séparés. Vous pouvez retirer les options inutiles avant tranchage. Les 3MF ne contiennent aucun ordre envoyé à l’imprimante.

![Aperçu des quinze plateaux](Plateaux-Kobra-S1.png)

## Ordre et choix des pièces

- **01 à 10** regroupent les pièces communes et les biellettes AliExpress K du ZIP de la bêta 52, hors couvercle optionnel du DHT22. Les six bras sont répartis entre 01 et 04. Les deux ponts des écrans figurent sur 10.
- **11** complète les antennes et l’arrivée USB-C selon votre montage. Ces accessoires proviennent de l’Atelier.
- **12 à 15** sont facultatifs. Seul le couvercle DHT22 du plateau 14 provient du ZIP de la bêta 52. Les autres pièces de ces quatre plateaux sont des accessoires de l’Atelier. Leur présence dans le simulateur ne garantit pas la compatibilité des fixations réelles.

| Plateau | Objets | PLA | Temps normal | Composition |
|---|---:|---:|---:|---|
| [01-gris-essai-chapes](plateaux/01-gris-essai-chapes.3mf?raw=true) | 3 | 9,35 g | 29m 25s | Un bras réutilisable, le témoin S3/S4 et la bague S3. |
| [02-noir-pied-lunettes](plateaux/02-noir-pied-lunettes.3mf?raw=true) | 2 | 80,86 g | 2h 16m 33s | Pied Q1 et monture à verres affleurants. Le pont droit de 10 mm fait partie de la monture. |
| [03-gris-mecanique](plateaux/03-gris-mecanique.3mf?raw=true) | 4 | 44,85 g | 1h 55m 29s | Plateau de rotation, bague du haut-parleur et supports d’antenne gauche et droit. |
| [04-gris-cou-et-bras](plateaux/04-gris-cou-et-bras.3mf?raw=true) | 8 | 48,13 g | 2h 14m 22s | Cinq autres bras, cou K, selle K et chapeau de bride. Conserver le bras du plateau 01. |
| [05-blanc-bas-du-corps](plateaux/05-blanc-bas-du-corps.3mf?raw=true) | 1 | 133,82 g | 4h 2m 9s | Partie inférieure tournante Q2. |
| [06-blanc-jupe](plateaux/06-blanc-jupe.3mf?raw=true) | 1 | 116,95 g | 4h 2m 48s | Jupe et supports intégrés de l’électronique. |
| [07-blanc-coque-haute](plateaux/07-blanc-coque-haute.3mf?raw=true) | 1 | 182,47 g | 4h 11m 14s | Coque supérieure de 160 mm, sans collerette. |
| [08-blanc-tete](plateaux/08-blanc-tete.3mf?raw=true) | 2 | 199,69 g | 7h 15m 29s | Façade avec logement intérieur aminci, face vers le haut, et dos de tête. |
| [09-blanc-toit](plateaux/09-blanc-toit.3mf?raw=true) | 1 | 24,25 g | 1h 4m 14s | Toit avec les passages du microphone. |
| [10-gris-camera-et-ecrans](plateaux/10-gris-camera-et-ecrans.3mf?raw=true) | 5 | 14,67 g | 34m 32s | Berceaux des deux écrans, deux ponts de maintien et platine caméra avancée. |
| [11-gris-accessoires](plateaux/11-gris-accessoires.3mf?raw=true) | 4 | 3,15 g | 11m 27s | Deux interfaces MG90S pour les antennes, cartouche USB-C et bride PD. |
| [12-noir-options-prises](plateaux/12-noir-options-prises.3mf?raw=true) | 3 | 0,28 g | 1m 38s | Conserver soit l’insert jack soit son obturateur. Supprimer l’obturateur de voyant si la LED est installée. |
| [13-blanc-options-pastilles](plateaux/13-blanc-options-pastilles.3mf?raw=true) | 2 | 5,69 g | 16m 20s | Deux pastilles de remplacement, uniquement si les moyeux achetés ne conviennent pas. |
| [14-gris-options-capteurs](plateaux/14-gris-options-capteurs.3mf?raw=true) | 2 | 2,40 g | 6m 32s | Couvercle DHT22 et cassette NFC. Retirer la cassette si le lecteur est absent. |
| [15-gris-options-fusibles](plateaux/15-gris-options-fusibles.3mf?raw=true) | 2 | 3,11 g | 10m 53s | Deux platines de fusibles. Vérifier les ancrages du pied Q1 et le format des porte-fusibles avant impression. |

## Façade et caméra

Utilisez ensemble la monture noire du 02, la façade blanche du 08 et la platine grise du 10. Les anciens porte-verres ne sont plus nécessaires. La façade est évidée uniquement par l’intérieur. Le tranchage de la paroi de 0,40 mm au bord de la caméra donne deux couches de 0,20 mm. Retirez les supports délicatement. Présentez la caméra à blanc et vérifiez la liberté de la lentille, puis les quatre coins de l’image avant collage. Le jeu théorique avec le barillet est de 0,30 mm. Les verres de montre plats de 39 et 29,5 mm de diamètre et de 1 mm d’épaisseur se montent depuis l’avant.

## Filament et temps

| Sélection | Blanc | Noir | Gris | Total | Temps normal |
|---|---:|---:|---:|---:|---:|
| 01 à 10 | 657,18 g | 80,86 g | 117,00 g | 855,04 g | 28 h 06 |
| 01 à 11 | 657,18 g | 80,86 g | 120,15 g | 858,19 g | 28 h 18 |
| 12 à 15 en totalité | 5,69 g | 0,28 g | 5,51 g | 11,48 g | 35 min |

Les estimations incluent les supports. Prévoyez une marge pour le démarrage de l’imprimante et les éventuelles reprises. Les projets sont prévus pour la Kobra S1, buse de 0,4 mm, PLA de 1,75 mm, trois parois et remplissage de 15 %. Le profil autorise les supports normaux, sans arbres.

## Contrôles et provenance

Les 15 projets ont été rouverts et tranchés dans Anycubic Slicer Next 2.0.0.7. Les 41 objets sont à l’échelle 1:1, avec au moins 12 mm entre les empreintes des objets groupés. Le profil de machine indique une zone d’exclusion vide. Le journal du trancheur signale qu’il ne peut pas trianguler cette zone. Les empreintes ont donc aussi été vérifiées indépendamment sur le plateau de 250 × 250 mm. Aucun essai physique n’a été effectué.

Le fichier `inventaire.json` donne les cotes, la provenance et les empreintes SHA-256. Les 18 références communes et les 5 références AliExpress K ont été vérifiées contre le [ZIP public de la bêta 52](https://github.com/tienou/reachy-mini-diy/releases/download/v0.1.0-beta.52/Reachy-STL-v0.1.0-beta.52.zip). Les dix autres références viennent de [l’Atelier bêta 52](https://github.com/tienou/reachy-mini-diy/tree/v0.1.0-beta.52/pollen-diy/pieces). Aucun bras ni aucune cale du montage Pollen ne figure dans les plateaux. Les notices et licences sont incluses.
