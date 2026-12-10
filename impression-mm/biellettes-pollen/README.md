# Biellettes Pollen

> **[Biellettes Pollen sur MG90S — montage non fonctionnel](../BIELLETTES-POLLEN-NON-FONCTIONNEL.md).** Les pièces spécifiques sont réservées à l’étude. Ne pas les commander ni les imprimer pour assembler le robot.

Le [dossier empilage](empilage/) conserve les bras et la visserie étudiés avec le Henge dans le pied. Le compartiment de 28 mm appartient à une étude antérieure.

**Bêta 30.** Le [compartiment de 28 mm](compartiment-28mm/) accueille les six biellettes Pollen, le Pi 4 et le Henge. Les mesures de la descente, du repos sans couple et du réveil accompagnent les STL.

**Nouveau montage à six bras identiques.** Le [STL commun de 40 mm](compartiment-28mm/bras-commun-S1-S6-40mm.stl) se monte sur les six MG90S avec les biellettes de 85 mm. [Montage et vérifications](compartiment-28mm/variante-S1-pollen/).

La [dernière étude de l’empilage et du passage des fils](../../pollen-diy/etudes/henge-sous-roulement/rotation-dans-alesage/flanc-moteur/fixations/) utilise les six bras communs.

## Montage antérieur sans le compartiment de 28 mm

**Décision pour le lot complet.** Les adaptateurs compacts S2, S4 et S6 ont été testés sur les six biellettes. Deux interférences restent dans le robot équipé, avec le haut-parleur et avec la fiche USB de la Servo 2040. Garder les chapes et attendre pour commander les six. [Essai complet et mesures](../../pollen-diy/etudes/bras-s3/lot-six/README.md)

Monter l’adaptateur sur le palonnier double du MG90S. Entraxe servo–bille de 40 mm, embase orientée à 60°, écrou M3 logé dans le bras, vis fraisée M3 × 18 depuis la bille. L’étude suppose deux trous de palonnier à ±9 mm et des ailes de 1,7 mm. Vérifier ces deux dimensions sur le servo livré.

Le jeu simulé entre l’adaptateur nº 3 et le palonnier nº 4 atteint 3,54 mm à la descente et 3,84 mm au réveil. Avec les contre-plaques de la révision 2 et le nouveau passage du DHT22, les bornes inférieures du jeu avec les fixations M2 sont de 3,11 mm côté contre-plaque et 6,60 mm côté fil. Pour reproduire le trajet entre le GPIO et la cassette, suivre le [plan de montage](../passage-dht22/plan-dht22.svg). Ce montage couvre la branche nº 3. Les cinq autres branches demandent leur propre contrôle.

L’essai du même adaptateur de 40 mm aux six emplacements montre des interférences. À la descente, les bras S2, S4 et S6 entrent dans la contre-plaque. Au réveil, S2 et S4 rencontrent encore la contre-plaque et S6 rencontre la platine. Pour monter un jeu complet de biellettes Pollen sur les MG90S, ces trois emplacements demandent une autre géométrie.
