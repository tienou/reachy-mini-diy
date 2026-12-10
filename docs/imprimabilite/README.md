# Imprimer Reachy sur l’Anycubic Kobra S1

> **[Biellettes Pollen sur MG90S — montage non fonctionnel](../../impression-mm/BIELLETTES-POLLEN-NON-FONCTIONNEL.md).** Les pièces spécifiques sont réservées à l’étude. Ne pas les commander ni les imprimer pour assembler le robot.

Pour les six biellettes Pollen sur le pied de 21 mm, le [guide du bras et de la jupe corrigés](../../impression-mm/biellettes-pollen/empilage/) indique les orientations et les masses du dernier tranchage. Les tableaux ci-dessous conservent leurs références de STL et de révision.

**Les 48 références du kit ont été tranchées en PLA avec une buse de 0,4 mm et des couches de 0,20 mm.** Dix références sortent avec **zéro support généré** dans la pose indiquée. Pour les autres, le tableau donne une pose testée avec des supports classiques. Aucun des parcours retenus ne demande d’utiliser des supports en arbre. La validation porte sur les parcours calculés ; aucun exemplaire n’a été imprimé pour cette étude.

Pour les deux nouveaux moyeux d’antenne MG90S, retourner l’interface de 180° autour de X. Compter **0,82 g par interface**, soit environ **1,64 g pour les deux** en les imprimant séparément.

**[Voir les orientations des 48 STL, pièce par pièce](orientations.md)** · [Télécharger les mesures de filament et de temps](tranchage-kobra-s1.csv) · [Lire les essais de tranchage](tranchage-kobra-s1.md)

## Par quoi commencer

1. **Tester les réglages sur une petite pièce.** La bride du haut-parleur de l’empilage JR, le couvercle du DHT22, la bride de la cartouche PD et le gabarit d’entraxe de 85 mm se posent dans leur orientation de fichier et se tranchent sans support. Pour le haut-parleur de l’empilage JR, dupliquer `Bride-HP-imprimer-3.stl` trois fois au total.
2. **Pour le plateau du guide JR, retourner la pièce de 180° autour de X.** Le trancheur génère alors **5,25 g de supports classiques**, contre 20,40 g dans la pose initiale. Conserver les supports sous les parties suspendues et dégager soigneusement les passages JR au démontage. Un cordon doit pouvoir coulisser sans accrocher avant de remonter le mécanisme.
3. **Poser la jupe de l’empilage dans son orientation de fichier.** Elle demande **33,30 g** de support classique. Retournée, elle en demande **155,27 g**. Sous les tablettes, vérifier dans l’aperçu que les supports peuvent ressortir par l’ouverture après impression.
4. **Tourner les demi-têtes de 90° autour de Y.** La face avant demande **+90°** et **12,95 g** de supports. L’arrière demande **−90°** et **23,90 g**. Examiner les portées des verres, les logements des moyeux et les bords visibles dans l’aperçu. Vérifier que les conduits des microphones restent libres.
5. **Bras spécifiques aux biellettes Pollen.** Les mesures de tranchage restent documentées pour l’étude du prototype non fonctionnel.

## Choisir les pièces du bon montage

Le tableau couvre 32 références communes (options et pièces d’essai incluses), 12 références Pollen, le gabarit AliExpress et les 3 références de l’empilage JR. Les fichiers S1 à S6 historiques et le bras commun sont des variantes du même montage. Les deux contre-plaques correspondent aux versions avec et sans retenue radar. Imprimer les pièces associées à sa configuration évite de compter plusieurs jeux de bras ou deux supports concurrents pour le haut-parleur.

**Deux façons de raccourcir la préparation du plateau.** Pour l’ancien support de haut-parleur, orienter une seule fois `patte-hp-1.stl` et placer **trois exemplaires** sur le plateau. Les trois pattes ont le même dessin dans la CAO (épaisseur 2,30 mm, trou Ø2,76 mm et déport de la lèvre 3,05 mm). Leurs positions angulaires autour du haut-parleur expliquent les trois noms de fichier. Au montage, orienter chaque lèvre vers le bord du haut-parleur. Pour la variante historique Pollen à six bras spécifiques, les fichiers S2, S5 et S6 ont **la même empreinte SHA-256**. Leur mesure de tranchage est donc identique.

## Interpréter le besoin de support

Les normales des triangles et les faces planes ont servi à proposer des orientations. Les parcours du trancheur ont ensuite servi à choisir entre les poses testées. Une orientation qui paraît économique géométriquement peut faire décoller une extrémité dès les premières couches. C’est particulièrement sensible sur la contre-plaque et les bras.

Un tracé classé `Bridge` dans le G-code peut traverser plusieurs petites zones déjà soutenues. Sa longueur signale une zone à inspecter dans l’aperçu couche par couche, sans mesurer directement la portée dans le vide. Sur les petites pièces avec quelques centièmes de gramme de support, contrôler le départ de chaque bossage avant de désactiver les supports ou de les limiter à une zone peinte. Les masses estimées dépendent du profil, de la version du trancheur et de la pose choisie.
