# Réimplantation de la Servo 2040 dans la coque Pollen

**La carte dispose d'un emplacement qui dégage le mécanisme. L'assemblage électronique complet reste à résoudre avant d'imprimer ou d'acheter les six biellettes.**

L'essai conserve les six biellettes Pollen de 85 mm, les MG90S et les adaptateurs de 40 mm. Il utilise la coque et le bras S1 du précédent essai, les neuf fiches JR, leurs sorties, le bornier EXT, la fiche USB coudée et le cadre de la carte. La forme extérieure reste celle du prototype.

| Implantation étudiée | Résultat |
|---|---|
| Carte déplacée avec les équipements à leur place | Pour la candidate la mieux classée, le circuit imprimé seul touche la biellette nº 1 pendant la descente, le repos et le réveil. Sa distance à la coque est de 1,37 mm au minimum. |
| Déplacement possible du MakerMind, de sa bague et des deux platines | Les 24 essais laissent au moins une interférence ou moins de 3 mm avec une pièce à conserver sur les poses de présélection. |
| Carte centrale, position du circuit en mm (−9,24 ; −4,51 ; 59,97) dans le repère d'étude | Au moins 3 mm entre la carte équipée et chacune des six branches, la coque, le MakerMind, la tête et le cordon DHT22 sur le cycle simulé. Le Pi, le Henge et la platine occupent une partie du même volume. La contre-plaque est à 1,76 mm. |
| Recherche d'une nouvelle place pour le Pi avec la Servo au centre | Douze positions affinées avec les prises du Pi, en autorisant aussi le déplacement du Henge, du haut-parleur et des platines. Même la mieux classée touche la coque, les biellettes 1 et 4 et la Servo centrale. |

## Vérification du dodo et du réveil

Avec la carte centrale équipée, le minimum calculé est de 15,54 mm avec la biellette nº 1, 15,85 mm avec son adaptateur, 18,78 mm avec la coque supérieure, 10,26 mm avec le fil DHT22 et 3,89 mm avec la bague du haut-parleur. Ces valeurs sont arrondies vers le bas.

Avec la carte centrale, la tête conserve les quatre zones d'appui sur chacun des 120 relevés à une seconde d'intervalle, moteurs sans couple. L'emprise au repos est de 155,00 mm en largeur et 200,69 mm en profondeur. Au réveil, la référence de tête revient à 0,058 mm et 0,111° du neutre. Les gabarits électroniques sont contrôlés par balayage géométrique séparé. Le mouvement simulé peut donc aboutir même lorsque deux pièces électroniques occupent la même place.

## Méthode et limites

La recherche explore trois niveaux et quatre secteurs, avec les deux orientations de la fiche USB. Les 24 présélections de chaque configuration sont affinées sur un champ de distances, puis comparées sur les maillages. Des secteurs voisins peuvent converger vers la même position. Les meilleurs essais latéral et central sont rechargés en MuJoCo, avec vérification du repère des huit maillages déplacés. Le jeu est mesuré pendant les trois phases sur les poses du cycle avec une tolérance de balayage de 0,03 mm. Les scores du classement servent à comparer les positions et ne représentent pas des distances en mm.

Les fils jusqu'aux prises de la carte devraient être redessinés après choix d'une implantation constructible. Les départs de fils aux prises et le trajet DHT22 actuel sont inclus dans le contrôle de la carte centrale. La valeur de jeu du DHT22 s'applique à sa distance à la carte, pour le trajet existant. Cette recherche échantillonnée n'exclut pas toutes les autres implantations possibles.

[Mesures et paramètres des essais](mesures.json) · [Script de reproduction](../../reimplantation_servo.py)
