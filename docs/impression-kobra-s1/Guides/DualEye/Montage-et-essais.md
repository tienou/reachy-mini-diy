# DualEye 1,28″ • Montage avec verres • V2

**Montage d’essai, à vérifier sur les pièces réelles.** Le lot contient la monture noire avec les deux verres de montre et quatre pattes. Utiliser uniquement la monture avec verres, les disques Ø39 et Ø29,5 mm d’épaisseur 1 mm et la caméra centrale OV4689. La façade blanche reste identique. Ce lot est commun aux deux montages de biellettes. Conserver les anciens fichiers séparément. La variante DualEye remplace les deux cartes ESP32-C3 et leurs supports, leurs ponts et la dérivation en Y. Aucun écran 0,71″ n’est à ajouter.

## Avant toute séparation des écrans

1. Vérifier la référence Waveshare 32267, ESP32-S3-DualEye-LCD-1.28 sans tactile. Essayer les écrans et le programme sur la carte intacte. La [documentation Waveshare](https://docs.waveshare.com/ESP32-S3-DualEye-LCD-1.28) décrit la séparation, ses restrictions de retour et le branchement sans la partie USB-C centrale. Vérifier la révision, le sens des contacts, les longueurs de nappe et des extrémités renforcées.
2. Imprimer uniquement le projet 01, puis présenter la patte sur l’entretoise inférieure du côté processeur, derrière le grand œil. Vérifier d’abord la position de la fiche sur carte intacte sans forcer. Le prototype reprend les points M2 du [plan et du STEP Waveshare](https://docs.waveshare.com/ESP32-S3-DualEye-LCD-1.28/Resources-And-Documents). Les tolérances, la tenue des inserts et les jeux après impression restent inconnus.
3. Vérifier la profondeur réelle de filetage, la longueur sous tête et l’outil. Le prototype utilise une M2 × 12 en bas du grand œil, tête non fraisée Ø4 mm maximum et hauteur 1,6 mm maximum. Traversée de matière de 10,2 mm, engagement nominal de 1,8 mm. Les trois autres pattes utilisent chacune une M2 × 4 avec 2 mm d’engagement nominal. Les tiges entrent volontairement dans les inserts taraudés. Ne pas serrer en butée.

## Impression et montage

La buse prévue mesure 0,4 mm. Les 3MF ont été retranchés dans Anycubic Slicer Next en PLA, couche de 0,20 mm. Les temps sont des estimations. Les STL conservent leurs coordonnées d’assemblage en millimètres.

| Projet | Contenu | PLA | Temps |
|---|---|---:|---:|
| 01 | Patte inférieure du grand œil | 0,59 g | 5 min 13 s |
| 02 | Trois autres pattes | 0,56 g | 3 min 16 s |
| 03 | Monture avec verres | 18,95 g | 46 min 33 s |

**Brancher la fiche SH1.0 avant de présenter la longue vis.** Pour démonter, retirer la vis avant de débrancher la fiche. Une fois la vis montée, l’approche rectiligne de la fiche ne laisse que 0,31 mm. Une tige d’outil de Ø4 mm a été contrôlée par l’arrière avant fermeture de la tête. Le passage du manche reste à vérifier. Les quatre talons ont chacun environ 11 mm² de surface de collage et un jeu nominal de 0,10 mm prévu pour l’adhésif. Vérifier le positionnement et le maintien à blanc avant collage. La résistance au serrage, au vieillissement et aux vibrations n’a pas été mesurée.

## Câbles et distances

| Contrôle géométrique nominal | Jeu |
|---|---:|
| Tête de vis inférieure et fiche en position finale | 4,71 mm |
| Tige de cette vis et fiche | 1,31 mm |
| Patte imprimée et fiche | 0,51 mm |
| Écrans et monture | 0,70 mm |
| Nappe des yeux et caméra | 2,09 mm |
| Nappe des yeux et nappe reSpeaker | 4,45 mm |
| Nappe des yeux et patte inférieure | 3,72 mm |
| Fil d’alimentation et cordon GY-521 | 1,35 mm |
| Monture et XIAO, point préexistant | 0,25 mm |

La nappe orange est une FFC 18 contacts dans la tête. Le trajet nominal mesure 195 mm hors connecteurs, en supposant 5 mm d’insertion au total sur une nappe d’environ 200 mm. Laisser 1,90 mm droit avant chaque premier coude de rayon 2,40 mm. Les autres courbures utilisent 4 mm. Ce sont des valeurs de CAO. Si les extrémités rigidifiées vont plus loin ou si le fabricant exige un rayon supérieur, modifier le tracé avant montage. Ne pas plier sur un renfort. Les essais de 190 à 200 mm libres et de 10 × 0,30 à 10,5 × 0,35 mm sont des scénarios géométriques. La courbe représentée suppose une nappe maintenue en place. Contrôler sa tenue sans traction, ses débattements et les deux sorties de connecteurs sur le matériel.

Le câble rouge est un volume de réservation de Ø3 mm de la fiche à la jonction dans la tête. Longueur modélisée de 58,15 mm, rayon minimal de 7,98 mm. Le modèle de fiche fait 16,5 × 4,5 × 4,99 mm. Vérifier la fiche et les conducteurs du câble 14 contacts fourni. Le modèle ne valide pas le passage de la totalité des 14 fils en faisceau dans le cou. Les deux CSV donnent le trajet central en coordonnées de tête, X avant, Y latéral, Z haut.

## Essais MuJoCo

Chaque montage a exécuté 20 cycles avec les 20 émotions, quatre hochements « oui » supplémentaires, la descente, 2 s sans couple et le réveil. Les quatre zones d’appui sont chargées aux deux contrôles de chaque repos. Les amplitudes demandées sont atteintes sur les pics contrôlés. Le sous-ensemble de tête reçoit une surcharge d’essai de 10 g, répartie aux deux yeux en plus de la masse de référence de 279,26 g. Ce n’est pas une pesée.

| Mesure | Pollen sur MG90S | AliExpress K sur MG90S |
|---|---:|---:|
| Positions contrôlées | 47 693 | 78 410 |
| Repos à quatre appuis | 20/20 | 20/20 |
| Écart maximal de retour au neutre | 0,115 mm et 0,083° | 0,064 mm et 0,112° |
| Distance minimale monture–coque | 2,285 mm, réveil après peur | 2,136 mm, descente après contrariété |

Le balayage couvre les 17 volumes du DualEye et de la monture contre les solides en mouvement relatif, antennes comprises. Seule la monture passe sous 3,10 mm du corps. Le solveur échantillonne les trajectoires et utilise une tolérance de 0,025 mm. Le complément de fil jusqu’à la jonction a été vérifié en post-traitement. Le contrôle distinct de la gaine Ø9 mm utilise les trajectoires archivées dans l’Atelier. Les CSV et les journaux sont joints.

**Points indépendants des écrans.** Sur Pollen, le minimum entre vis haute et œil de S3 atteint 0,157 mm pendant la frustration. Les chapes AliExpress restent modélisées par des enveloppes avec des butées supposées proches de 15° en bas et 24° en haut, atteintes en simulation. Mesurer leur débattement réel. La vérification ne qualifie ni la force des moteurs réels, ni la fatigue de la nappe, ni l’intégrité électrique. La version installée de l’Atelier et les lots précédents restent inchangés.
