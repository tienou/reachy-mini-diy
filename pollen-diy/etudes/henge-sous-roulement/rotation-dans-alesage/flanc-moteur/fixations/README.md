# Fixations du Pi 4, de la Servo 2040 et du haut-parleur

> **[Biellettes Pollen sur MG90S — montage non fonctionnel](../../../../../../impression-mm/BIELLETTES-POLLEN-NON-FONCTIONNEL.md).** Les pièces spécifiques sont réservées à l’étude. Ne pas les commander ni les imprimer pour assembler le robot.

Le [montage Pollen étudié](../../../../../../impression-mm/biellettes-pollen/empilage/) utilise les six bras à rampe de 1,25 mm et la jupe à deux languettes raccourcies. Après génération des fixations, lancer `controle_montage_pollen.py DOSSIER --mesurer` pour rejouer le cycle et les expressions. Le contrôle de distances nécessite python-fcl 0.7.0.11. Les études ci-dessous documentent les étapes antérieures.

[Ouvrir l’assemblage FreeCAD](../Implantation-HP-horizontal.FCStd). Du bas vers le haut, le Henge se trouve dans le pied, puis viennent le Raspberry Pi 4, la Servo 2040 et le haut-parleur MakerMind horizontal. Les emplacements du DHT22 et du radar LD2450 sont conservés.

## Pièces du prototype

| Pièce | Quantité | Montage |
| --- | ---: | --- |
| [Jupe avec les supports intégrés](pieces/Jupe-supports-Pi-Servo-HP.stl) | 1 | Quatre points de fixation pour chaque carte. Le Pi est remonté de 1,9 mm dans le volume existant. |
| [Bride du MakerMind](pieces/Bride-HP-imprimer-3.stl) | 3 | Les brides portent sur le rebord du haut-parleur. Vérifier son épaisseur réelle avant serrage. Le modèle prend 1,41 mm sur un haut-parleur de Ø50 × 23,8 mm. |
| [Plateau fixe avec trois sorties de fils](pieces/Plateau-guides-lacet.stl) | 1 prototype | Présenter les fils réels à la main avant de retenir cette pièce pour le montage définitif. |

## Dodo et réveil

Avec les six biellettes Pollen, la tête garde ses quatre zones de contact sur le corps pendant les 120 relevés en dodo, couple coupé. Au réveil, l’écart au neutre atteint 0,063 mm et 0,113°. La borne inférieure la plus petite aux nouvelles fixations est de 3,047 mm entre le support du Pi et la Servo 2040. Le calcul inclut les vis, les prises modélisées et les trois brides. Il exclut les contacts d’assemblage prévus. [Cycle MuJoCo](mouvement.json) · [Jeux des fixations](jeux-fixations.json)

| Hauteur antennes comprises | Pollen | DIY |
| --- | ---: | ---: |
| Éveillé au neutre | 41,53 cm | 46,75 cm |
| Dodo | 22,72 cm | 27,56 cm |

Le pied mesure 155 × 155 mm. En dodo, antennes entières comprises, le prototype occupe 155 × 200,66 mm au sol. [Encombrements mesurés](dimensions-mm.json)

## Boucles près du moteur de rotation

Trois boucles de longueur constante modélisent la traversée entre la partie fixe et la partie tournante. Sur la course de −90° à +90°, la borne géométrique est de **3,015 mm avec les pièces mobiles** sur chacune des trois boucles. Entre gaines, la borne la plus basse est de 1,43 mm entre F2 et l’alimentation du Pi. Le JR garde au moins 3,19 mm avec F2 et 14,72 mm avec le fil du Pi. [Distances aux pièces](jeux-boucle.json) · [Jeux entre fils et longueurs des boucles](controle-fils.json)

**Passage du cordon JR.** Le guide fixe infléchit progressivement le cordon le long du MG90S. Sur sa fibre centrale, le rayon est d’au moins **6,55 mm dans le guide** et **5,09 mm sur la boucle libre**, sur toute la rotation. Le point serré de l’ancienne sortie descendait à 1,74 mm. Le modèle garde une enveloppe de Ø2,8 mm pour le cordon et conserve les deux points de reprise. Prévoir **environ 174 mm de cordon entre ces deux points**, en plus des tronçons qui vont aux prises. Présenter le cordon réel dans son sens de flexion naturel et tourner à la main jusqu’aux deux butées pour vérifier qu’il suit la boucle sans tirer sur les prises.

## Bras des MG90S

L’étude historique utilise six exemplaires du [bras commun de 40 mm](../../../../../../impression-mm/biellettes-pollen/compartiment-28mm/bras-commun-S1-S6-40mm.stl). Le raccord de moyeu fait 3,2 mm. Sur S3, l’entretoise de 2,5 mm et la vis M3 × 18 restent utiles. Avec la même vis M3 × 14 que sur les autres branches et l’entretoise retirée, le jeu bras–œil tombe à 0,99 mm au réveil, contre 3,33 mm observés avec l’entretoise. [Essai sans entretoise](S3-sans-entretoise.json)

Sur le cycle complet, le bras droit essayé aux six positions atteint le contact sur S4 et ne laisse que 1,26 mm de jeu garanti sur S3. Avec le bras commun, ces deux bornes passent respectivement à 1,48 mm et 3,30 mm. Ces mesures concernent le bras et l’œil de sa propre biellette. Les 3 mm demandés pour les câbles sont vérifiés séparément. [Comparaison des six branches](comparaison-bras.json)

## Reproduire les essais

Avec Python, MuJoCo, NumPy, SciPy, Pillow et manifold3d installés, lancer dans ce dossier, dans l’ordre, `python champ.py`, `python supports.py`, `python plateau.py`, `python controle_montage.py`, `python certifier_boucle.py` puis `python controle_fils.py`. Le premier lancement sur un nouveau clone extrait les maillages et le cycle de référence de [scene-base.zip](scene-base.zip) dans le cache local `build/`. Le modèle matériel conserve ses [attributions](../../../../../../NOTICE).
