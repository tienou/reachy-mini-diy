# Combien de PLA pour Reachy ?

Dans l’Atelier Windows bêta 26, **Pièces à imprimer → PLA par couleur** calcule les besoins d’après les STL de la version installée et les couleurs choisies. Pour son lot complet de 34 exemplaires, le tranchage donne **781,37 g**, supports compris. Les mesures ci-dessous concernent le lot du 6 décembre.

**Réserver 930 g de PLA de 1,75 mm, soit environ 312 m.** Une bobine pleine de 1 kg couvre les pièces du robot, les options, les deux gabarits et une marge de 20 %. Si la couleur importe peu, plusieurs restes de bobines conviennent aussi. Avec une bobine entamée, déduire le poids de la bobine vide pour connaître le PLA disponible.

## Consommation par montage

| À imprimer | Exemplaires | PLA consommé, supports compris | Longueur |
|---|---:|---:|---:|
| Robot avec les bouchons du jack et du voyant, sans options amovibles | 29 | 767,8 g | 257,4 m |
| Robot avec DHT22, cassette NFC, insert jack et voyant | 30 | 771,3 g | 258,6 m |
| Toutes les pièces du ZIP, y compris les deux bouchons et les deux gabarits d’essai | 34 | 773,9 g | 259,5 m |

Le dossier `impression-mm` contient **32 STL distincts**. Imprimer **deux exemplaires** de `antenna_interface_3dprint.stl` et de `pastille_antenne_repli.stl`. Les supports d’antenne gauche et droit ont chacun leur fichier. Imprimer un seul cou avec selle intégrée. Les tiges d’antenne, les biellettes métalliques, les cartes, le roulement et la visserie proviennent du matériel de montage.

## Où passe le filament ?

| Ensemble | PLA total | Dont supports à retirer |
|---|---:|---:|
| Corps haut et bas, pied, plateau tournant | 370,1 g | 34,4 g |
| Demi-coques de tête, toit micro, lunettes, pièces d’antenne et d’optique | 239,5 g | 74,9 g |
| Platines électroniques, fixations, cartouche USB-C, bouchons du pied | 130,5 g | 56,7 g |
| Cou avec selle et chapeau de bride | 27,8 g | 9,0 g |
| **Robot avec bouchons** | **767,8 g** | **175,0 g** |

Les plus gros postes de support sont la demi-coque arrière de tête (48,8 g), la platine Henge/Servo (34,3 g) et sa contre-plaque (22,2 g). Ces trois pièces sont les premières à réorienter dans le trancheur pour économiser du PLA. Le montage avec options ajoute le couvercle du DHT22 (1,47 g), la cassette NFC (2,07 g) et l’insert jack (0,10 g). Il libère les deux bouchons (0,23 g en tout). Les réservations du radar, du capteur de lumière et du gyroscope sont intégrées aux pièces déjà comptées. Le gabarit de façade et la jauge Phonocar ajoutent 2,37 g.

Pour choisir les couleurs, les quatre grandes pièces extérieures à elles seules consomment **464,7 g** avec les supports de la même couleur (corps haut, corps bas, tête avant et tête arrière). Le pied, la monture des lunettes et les deux porte-verres consomment ensemble **68,1 g**.

## Comment la mesure a été faite

Tranchage local du 6 décembre 2026 avec **AnycubicSlicerNext 2.0.0.7**, profil Anycubic Kobra S1 à buse de 0,4 mm. Paramètres utilisés pour reproduire l’estimation :

- PLA monochrome de densité 1,24 g/cm³, diamètre 1,75 mm.
- Couches de 0,20 mm, trois parois, cinq couches de dessus et trois de dessous, remplissage en grille à 15 %.
- Un STL par plateau, orientation et placement automatiques. Supports arborescents automatiques à 30°, autorisés sur les pièces et sur le plateau.
- Pour chaque pièce, lecture des grammes et millimètres calculés dans le G-code. Les supports et leurs interfaces sont estimés à partir des déplacements d’extrusion identifiés par le trancheur. Bordures comprises. Les totaux utilisent les quantités d’assemblage.

Les 20 % de réserve couvrent amorçages, essais et petites reprises. Réimprimer entièrement le haut du corps demande à lui seul environ 168 g. Un changement d’orientation, des supports peints, un profil différent ou plusieurs couleurs sur une même pièce changent le total. La mesure porte sur les parcours calculés. Aucune impression n’a été lancée.

Empreinte des 32 STL tranchés : `27f1ce253340da2710d7bab878179bc92d8be747427a0c8dc6f86a53d203be06`. SHA-256 de la liste des fichiers de `impression-mm/`, triés par chemin, une ligne par fichier au format `empreinte-SHA256  chemin` avec fins de ligne LF.
