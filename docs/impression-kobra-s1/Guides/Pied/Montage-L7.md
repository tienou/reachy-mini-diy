# Pied principal L7 • Reachy DIY

**Aujourd’hui, imprimer seulement Pied-L7-noir.3mf.** Le STL correspond à la même pièce. Cette variante indépendante remplace le pied Q1 dans le montage à blanc. Ne pas imprimer également l’ancien pied pour ce montage. Les plateaux historiques ne sont pas modifiés. Le second module et la cale ne sont pas à imprimer.

![Implantation dans le pied et option future](Pieds-L.png)

## Montage à blanc du pied principal

1. Imprimer en noir à 100 % sur la Kobra S1, buse de 0,4 mm. Estimation de 63,57 g de PLA et 1 h 57 min en mode normal. Inspecter les supports dans le trancheur et dégager les petits passages de colliers. Le PLA sert au prototype. La tenue à la chaleur et le comportement aux vibrations sont à valider sur pièces.
2. Repérer le méplat arrière des prises. Garder la prise USB-C, la bascule, le jack et le voyant à leurs emplacements habituels. La carte de coupure Q1 reste près de l’arrière. Q2 reste dans le corps. Le Henge se place au centre. Les deux porte-fusibles précâblés de 47,24 × Ø10,3 mm se posent côte à côte dans les berceaux en avant du Henge. F2 est le plus proche de l’avant. Les berceaux intégrés occupent la place des anciennes platines de fusibles.
3. Enfiler les colliers avant de poser les composants. Les deux passages du Henge et les deux passages des fusibles sont décalés. Réserver des liens de 2,5 mm de largeur et 1 mm d’épaisseur maximum. Mettre les têtes de serrage sur le côté, loin du plateau et des cosses. Vérifier la tension, l’isolation, l’absence d’arêtes et le passage réel des connecteurs avant alimentation. Les têtes et le serrage des colliers restent à essayer.
4. Le câble entre le Henge et F2 suit l’arrondi de la paroi, avec un décalage progressif vers le centre jusqu’à 1,2 mm. Conserver les extrémités, sans tirer sur les départs. Le fichier CSV donne l’axe en mm depuis le bas du pied. X pointe vers l’avant et Y vers la gauche du robot.
5. Les trois trous sous le pied peuvent rester libres aujourd’hui. Ils sont prévus pour de futurs [inserts M3 courts de longueur 3 mm](https://cnckitchen.store/de/products/heat-set-insert-m3-x-3-short-version-100-pieces). Alésage nominal Ø4 mm, fond borgne à Z 4,25 mm, sommet des bossages à Z 5,25 mm. Vérifier d’abord le diamètre imprimé et la profondeur sur un essai d’insertion. Ne pas chauffer le pied avec l’électronique installée. Ne laisser dépasser aucun insert sous le pied.

## Contrôles numériques

- Le pied conserve 27,85 mm de hauteur. Le STL relu est constitué d’un seul solide fermé. Le projet 3MF contient uniquement ce pied. L’écart maximal entre sommets du STL et du 3MF après recentrage est inférieur à 0,001 mm.
- Tranchage du projet réussi en 174 couches. Le logiciel Anycubic a signalé qu’il ne pouvait pas créer les triangles d’exclusion. Le profil Kobra S1 ne définit aucune zone exclue. Les déplacements d’impression de l’objet sont dans le plateau de 250 × 250 mm. La purge intégrée au profil machine reste distincte du modèle. Aucun G-code à lancer directement n’est fourni.
- Pour les deux versions de biellettes, les volumes ajoutés ont été vérifiés contre les pièces du pied. Contact de portée voulu sous le Henge. Réserve nominale de 0,10 mm au rayon dans les berceaux des fusibles et 0,75 mm au voisinage de Q1. Vérifier le serrage après impression. Les contacts d’origine des vis de pivot dans les avant-trous restent inchangés.
- Sur la route modifiée du Henge à F2, 1,24 mm avec la paroi fixe et 2,04 mm avec le fil voisin le plus proche. Sur le tronçon fixe au départ de F2 vers le haut, le jeu minimal avec le pied est de 0,76 mm. Le passage fixe du Pi est à 1,77 mm du pied. Les contacts métalliques non isolés sont à exclure au montage.
- Balayage de 561 angles du pivot entre −14° et +14°. Le jeu minimal calculé entre les ajouts au pied et le corps mobile est de 2,15 mm. Ce contrôle porte sur les modifications basses. Il ne constitue pas un nouvel essai du cou ni une validation routière.

## Interface réservée au second module

| Ancrage vu dans le repère du robot | X (mm) | Y (mm) |
|---|---:|---:|
| Arrière gauche | −43 | +27,8 |
| Arrière droit | −43 | −27,8 |
| Avant | +52,15 | 0 |

Le modèle d’étude prévoit trois vis M3 par le dessous, accessibles sans ouvrir le pied principal. Exemple géométrique à confirmer sur le futur module de 54 mm, vis de 50 mm avec portées à 7,5 mm du dessous et pénétration nominale de 3,5 mm. Choisir la longueur définitive après mesure de la profondeur utile et de l’appui. Ce montage n’est pas encore éprouvé à l’arrachement.

Le volume commun d’étude fait 145 mm de diamètre maximal et 54 mm de haut. Ces dimensions laissent le robot à sa hauteur actuelle si le module est retiré. Elles ne constituent pas une recherche de hauteur minimale. Le modèle prend en compte la POWERTECH PT-1639 (97 × 54,5 × 22,2 mm) et l’INIU P62-P1 (110 × 71 × 29 mm), séparément. Aucune cale, retenue de batterie définitive ou ventilation qualifiée. Les gabarits demeurent virtuels.

La sortie arrière Ø18 mm est centrée à Y +14,5 mm, Z 38,5 mm depuis le dessous du module, sous la prise USB-C du pied. Une fiche droite de 13 × 7 mm passe dans les deux orientations avec 1,61 mm de jeu dans le modèle. Vérifier la surmoulure et la partie anti-pli du câble réel. Rayon de la boucle extérieure modélisée de 18 mm. Prévoir le dégagement arrière de cette boucle. Dans le module, la POWERTECH est simulée avec une fiche droite. Pour l’INIU, l’essai suppose une fiche coudée de 10,5 mm de profondeur, une position de port hypothétique et un câble Ø4 mm. Au plus serré, ce câble a 0,43 mm de jeu fixe avec le logement et 0,67 mm avec la batterie. Il faudra reprendre le guidage suivant le cordon choisi avant de produire le module.

Pour charger la batterie séparément, arrêter le Pi et couper le robot, débrancher le cordon USB-C extérieur, dévisser le module en le soutenant et retirer la batterie. Le chargeur secteur USB-C habituel du robot peut alors reprendre l’unique entrée du pied. Ne jamais réunir deux alimentations avec un câble en Y.

## Limites du modèle Hoverboard

Le pied seul et le module reprennent le dessous du modèle Pollen body_foot_3dprint. Sur 150 hauteurs de 0,05 à 14,95 mm, l’écart maximal sur les quatre dimensions extrêmes X et Y est inférieur à 0,001 mm. Ce contrôle de silhouette ne garantit ni les prises du verrou, ni la résistance, ni l’espace pour les roues. Les ouvertures d’origine sont adaptées au DIY.

[Pollen destine son Hoverboard au Mini Wireless](https://store.pollen-robotics.com/products/reachy-mini-hoverboard). Les cotes du verrou, la charge admissible et la plage de centre de gravité n’ont pas été validées pour le DIY. Tester d’abord l’appui et le déverrouillage hors tension. La batterie et le module déplacent le centre de gravité. Ne pas lancer l’équilibrage sur la seule foi de la simulation.

## Provenance

Pied de Reachy Mini par Pollen Robotics, adaptation DIY par Étienne Gaillard et variantes locales. Reprofilage, fixations, passages de colliers et prééquipement de module ajoutés dans cette étude. Voir NOTICE et licences jointes. CC BY-NC-SA 4.0 pour les géométries concernées.
