# Imprimer le prototype à coque Pollen

**Bêta 47** · Pour reproduire la vue AliExpress K, prenez le [jeu de trois pièces raccourcies de 9 mm](biellettes-aliexpress/prototype-chapes-K/compact-9mm/) et les [deux pièces du petit œil](communes/oeil-c3/). L’aperçu à deux écrans est une étude visuelle. Les anciens plateaux de tranchage comportent encore les pièces de la bêta 45.

**Pour les chapes AliExpress K**, la [notice du montage raccourci de 1,25 mm](biellettes-aliexpress/prototype-chapes-K/README.md) indique la jupe et la bague de haut-parleur à utiliser ensemble.

**[Biellettes Pollen sur MG90S — montage non fonctionnel](BIELLETTES-POLLEN-NON-FONCTIONNEL.md).** Le dossier spécifique conserve les STL à titre d’archive. Ne pas lancer leur impression pour assembler le robot.

**Bêta 34.** [Comparer les deux montages avec le même empilage](communes/empilage/). Le bras AliExpress à recul de 2 mm est une pièce d’essai unitaire.

**Bêta 33.** [Imprimer et essayer une interface de moyeu MG90S](communes/montage-moyeux-MG90S.md). Le [dossier empilage](communes/empilage/) regroupe la jupe, les brides du haut-parleur et le plateau avec le nouveau guide JR. Le [guide d’impression](../docs/imprimabilite/) détaille les orientations et les supports par STL.

**Bêta 30.** Le [compartiment de 28 mm](biellettes-pollen/compartiment-28mm/) accueille les six biellettes Pollen, le Pi 4 et le Henge. Les mesures de la descente, du repos sans couple et du réveil accompagnent les STL.

## Montage antérieur sans le compartiment de 28 mm

STL en millimètres, échelle 100 %. Pour cette révision, imprimer la coque supérieure et le couvercle du DHT22. Le [guide du capteur](passage-dht22/README.md) détaille les vis, le trajet du cordon et les mesures de jeu.

| Dossier | Utilisation |
| --- | --- |
| [communes](communes/) | Coque Pollen, tête, pied, fixations électroniques, guides et options. Le pied et les deux platines correspondent aux porte-fusibles précâblés Ø10 × 46 mm. La cassette DHT22 et sa grille sont intégrées au flanc avant. |
| [biellettes-pollen](biellettes-pollen/) | Adaptateur expérimental pour la branche nº 3, avec la biellette Pollen, un MG90S et la vis M3 × 18. |
| [biellettes-aliexpress](biellettes-aliexpress/) | Gabarit de réglage pour deux chapes K M3 et une tige filetée M3, pour étudier le montage sur cette même coque. |

Dans les variantes historiques décrites ci-dessous, le cordon du DHT22 suit le même trajet. Les adaptateurs S2, S4 et S6 révisés passent le cycle simulé. L’achat groupé des biellettes Pollen reste en attente à cause du haut-parleur et de la fiche USB. [Rapport des six branches](../pollen-diy/etudes/bras-s3/lot-six/README.md). Avec les chapes AliExpress déjà en stock, vérifier les dimensions de l’œil et son débattement sur le gabarit avant de découper les tiges. Choisir la contre-plaque selon la présence du radar et les obturateurs selon les prises montées.

### Passer d’un montage à l’autre

Le dossier `communes` rassemble les 32 STL partagés, options et pièces d’essai comprises. Utiliser la même coque, la même tête, le même pied, les mêmes supports électroniques et le même couvercle de DHT22. La position des axes du mécanisme reste la référence pour les deux montages (85 mm de bille à bille, 40 mm de l’axe du servo à celui de la bille inférieure).

Le [gabarit de 85 mm](biellettes-aliexpress/gabarit-entraxe-85mm.stl) se partage aussi sur l’établi. Avec deux piges de 3 mm, il sert à contrôler l’entraxe d’une biellette Pollen et à régler celui d’une biellette M3 assemblée. Une seule impression suffit. Il ne fait pas partie du robot.

| À choisir selon la biellette | Pollen | Chapes AliExpress K |
| --- | --- | --- |
| Liaison entre les deux axes | Biellette d’origine de longueur fixe | Deux chapes et une tige M3 à régler sur le gabarit |
| Montage côté MG90S | Adaptateur S3 de 40 mm, écrou logé et vis fraisée M3 × 18 | Portée de bille, entretoises et vis à choisir après mesure de la chape |
| Statut du montage réel | **Non fonctionnel** · archive d’étude | Expérimental · contrôler le débattement des deux yeux et le fil près de S4 |

Les licences et attributions accompagnent la distribution. Les pièces matérielles dérivées de Pollen sont sous CC BY-NC-SA 4.0.
