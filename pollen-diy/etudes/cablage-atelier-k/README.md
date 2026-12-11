# Où passent réellement les fils du prototype AliExpress K ?

Le fichier [extremites.csv](extremites.csv) inventorie les 70 extrémités des **35 liaisons** de la vue « Câbles » de la bêta 37. Le faisceau animé Ø9, la nappe FPC et le coaxial NFC sont des éléments supplémentaires. Le repère du tableau est le monde MuJoCo en millimètres au zéro des articulations. Ces coordonnées servent à recaler la CAO.

## Raccordements à reprendre

Le fil audio R15 démarre à 55,22 mm de la plus proche des deux sorties de fil du gabarit actuel du MakerMind. Les six branches qui remontent dans le cou (deux USB, GPIO, audio et deux servos d’antenne) convergent en (46,15 ; 35,94 ; 106,65). La première reprise du faisceau corrigé est en (46,15 ; 35,94 ; **134,65**). Les sept liaisons dessinées depuis la jonction côté tête commencent à 9,60 mm du dernier point de la courbe modélisée. Il faut prendre les repères des connecteurs et des brides dans l’assemblage actuel avant de choisir les longueurs de coupe.

Sur les 70 extrémités, 67 présentent un écart de plus de 3 mm à la référence indiquée. Pour un repère de faisceau, la mesure compare deux positions. Pour une carte ou un servo, elle mesure la distance **non signée** du point à la surface extérieure de son gabarit, qui peut englober plusieurs pièces. Elle ne localise ni les broches ni la sortie exacte du cordon. Ce nombre sert à classer les raccordements à reprendre. Il ne compte pas les collisions.

| Famille | Référence disponible | Limite pour le montage |
|---|---|---|
| Haut-parleur → reprise du cou | Deux extrémités d’amorces, orientation des cosses et bride basse | Le rayon de sortie de 39 mm et les fils Ø2,6 mm sont des hypothèses de CAO. Vérifier les soudures et le diamètre réel. |
| Flex / caméra / GPIO / antennes | Reprises basse et haute du faisceau animé Ø9 | Une gaine commune impose une répartition des fils dans sa section. Les six arrivées graphiques au même point ne donnent pas cette répartition. |
| Pied fixe → corps tournant | Modèle distinct des boucles d’alimentation F2, Pi et du JR sur ±90° | L’étude existante donne 3,015 mm face aux pièces mobiles et une borne de 1,43 mm entre gaines F2 et Pi. Le jeu entre deux gaines et celui à une pièce mobile sont deux contrôles différents. |
| Servo 2040 → MG90S S1 à S6 | Carter de chaque moteur, carte équipée | Relever la sortie effective du fil de chaque carter et l’axe d’enfichage de chaque JR. Les six cordons rejoignent la carte individuellement. |
| Fusibles, Henge, Pololu, interrupteur, jack, voyant | Gabarits du pied et du corps dans la scène K | La portion fixe côté pied et la portion entraînée par le corps ont des ancrages distincts. Repartir des sorties actuelles des prises. |
| DHT22, radar, lumière, gyroscope, NFC | Gabarits et liaisons optionnelles identifiés dans l’inventaire | Le solide du fil DHT22 utilisé dans les contrôles mécaniques et le trait R17 affiché proviennent de fichiers différents. Qualifier les options installées ensemble. |

## Proposition de passage pour les deux fils audio

Les deux sorties de fil du gabarit sont en (22,71 ; 24,32 ; 114,26) et (17,03 ; 30,52 ; 114,26). Le [tracé proposé](paire-hp.json) relie chacune à un point distinct dans la section de la première reprise Ø9. Les deux brins de Ø2,6 mm occupent respectivement **38,4 et 37,6 mm** sur ce tronçon seul. Les extrémités suivent la direction des amorces et la tangente de la gaine. Ces longueurs excluent la remontée jusqu’à la carte audio.

| Contrôle des deux brins | Plus petit écart observé |
|---|---:|
| Descente / dodo posé / réveil | 3,45 / 3,50 / 3,42 mm |
| 20 émotions et « oui » dans l’Atelier | 3,26 mm |
| Explorations directionnelles complètes | 3,09 mm côté bras S1 |
| Rayon de courbure minimal échantillonné | 3,62 mm |

Le calcul utilise les profils triangulés des deux brins, les poses enregistrées, les six bras, les biellettes, leur visserie, les carters, les cartes, le fil DHT22 modélisé et les principaux supports. Il distingue le mouvement directionnel complet de l’amplitude effectivement jouée pour chaque émotion. Ces chiffres sont des observations aux poses enregistrées. Les coordonnées des cosses et le rayon de courbure admissible des fils réels sont à relever. La place des autres conducteurs **dans la même gaine**, les attaches et les tolérances de montage doivent encore être vérifiées. Le fichier est un essai d’implantation, pas une longueur de coupe.

## Quelle pièce limite la hauteur ?

L’essai réutilise les **5 581 poses** du prototype K, y compris les poses des émotions, en millimètres. Les cosses et leurs amorces sont séparées du corps du haut-parleur et de sa bague. Une couronne témoin comprise entre les rayons 23 et 25 mm, sur les derniers 0,5 mm de hauteur, isole la zone du rebord avant. Ses dimensions intérieures restent une hypothèse. Les distances ci-dessous sont les minima observés sur ces poses.

| Test de translation verticale | Position initiale | −1 mm | −2 mm | −3 mm |
|---|---:|---:|---:|---:|
| Mécanisme descendu, HP fixe : chape haute S1 ↔ rebord avant | 3,062 | 2,062 | 1,062 | 0,062 |
| HP descendu aussi, Servo 2040 fixe : bague du gabarit HP ↔ carte équipée | 3,162 | 2,299 | 1,436 | 0,573 |
| Servo 2040 descendue aussi, support du Pi fixe : carte équipée ↔ support du Pi | 3,077 | 2,257 | — | — |

À la dernière pose de descente, le témoin sur le HP est à (6,80 ; 20,54 ; 134,36), près du rayon extérieur de 25 mm. Les cosses et leurs amorces passent à 21,66 mm de S1 à cet instant. Sur les six bras et les dix-huit volumes des biellettes, le minimum observé avec les cosses et leurs amorces est 4,42 mm, au réveil côté bras S2. La borne prudente de 3,032 mm publiée pour la chape et le HP reste cohérente avec l’observation à 3,062 mm.

Face à la Servo 2040, le point limitant du gabarit HP se trouve à **26,8 mm de l’axe**, sur la périphérie inférieure de la bague. Une réduction doit donc travailler la bague, les positions de la carte et ses supports. La réduction du pied doit aussi être vérifiée autour du Henge, des prises arrière et des boucles en rotation. Ces essais de translation ne constituent pas une recherche de la hauteur minimale après réimplantation.

Un essai complémentaire abaisse le mécanisme de **1 mm**, conserve les cartes et cherche une autre position du HP avec sa bague et ses cosses. Sur une grille de 1 445 positions (X et Y de −4 à +4 mm par pas de 0,5 mm ; Z de 0 à −1 mm par pas de 0,25 mm, orientation conservée), cinq poses suffisent à éliminer toutes ces positions avec la cible de 3 mm. Le meilleur compromis de cette grille est **2,68 mm** côté adaptateur S3. D’autres orientations, formes de bague ou dispositions du pied constituent des études distinctes.

## Biellettes Pollen

Les passages serrés S3 sont entre les pièces de leur articulation. Le meilleur compromis documenté laisse 1,99 mm entre la tête de vis et l’œil, 1,99 mm entre les vis S2 et S3 et 0,45 mm à la cale supérieure. Déplacer un câble ou translater ensemble les servos et la tête conserve les positions relatives de ces pièces. [Étude du montage Pollen](../../../impression-mm/BIELLETTES-POLLEN-NON-FONCTIONNEL.md).

## Recalcul de l’inventaire

Depuis la racine du dépôt, exécuter `python pollen-diy/etudes/cablage-atelier-k/inventaire.py` dans l’environnement des études MuJoCo avec python-fcl, NumPy et SciPy. L’inventaire utilise la scène K exportée, les trajectoires livrées avec l’Atelier et les mêmes lignes que la vue 3D.

La [variante raccourcie de 1,25 mm](compactage-125.md) combine deux dégagements de bague et une légère réorientation de la Servo 2040. Elle a été rejouée avec les six biellettes AliExpress K.

## MakerMind collé sur la bague Ø45 mm

Le haut-parleur mesure Ø50 × 20 mm. La saillie arrière centrale mesure Ø22 × 6,74 mm. Le rebord Ø50 repose sur une ouverture de Ø45 mm, soit 2,5 mm de portée radiale nominale. La face avant dépasse de 3 mm et l’arrière descend de 17 mm sous la portée. Les fils soudés traversent l’ouverture. Leur azimut, leur diamètre et leur courbure à la soudure restent à relever sur la pièce. Les 3 mm décrivent la hauteur frontale totale au-dessus de la bague. Le profil de la membrane et l’épaisseur de la tôle restent approximés dans l’enveloppe.

La bague est imprimable à plat et fixée à la jupe par trois vis M2 × 5. Le bord du HP est collé sur cette bague. Les clips et l’ancienne bague basse sont supprimés pour le montage K. Le plan de collage est à Z = 130,10 mm en position de référence et la face avant à 133,10 mm.

Sur les 5 581 poses archivées, le minimum HP–biellettes est de 3,07 mm en dodo. La bague conserve au moins 4,45 mm au mécanisme sur la descente. Un abaissement supplémentaire de 0,1 mm du mécanisme par rapport au Pi fixe ramène le jeu Pi–chape basse S5 de 3,104 à 3,004 mm. À 1 mm il reste 2,104 mm. En descendant aussi le Pi de 2 mm, l’essai statique laisse 3,26 mm entre Pi et coque inférieure et 4,02 mm avec le support de rotation. À 3 mm, la coque ne laisse que 2,26 mm. Une variante plus courte demande une reprise des ancrages et du câblage, notamment aux fiches et à la traversée du plateau. Les hauteurs de référence sont conservées.
