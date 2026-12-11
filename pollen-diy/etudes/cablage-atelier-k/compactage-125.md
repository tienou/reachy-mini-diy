# Essai de compactage du MakerMind de 1,25 mm · AliExpress K

La tête réveillée culmine à **466,05 mm**, contre **467,30 mm** sur la scène K de référence. En dodo, la hauteur passe de **275,61 à 274,36 mm**. L’emprise de l’ensemble endormi, antennes comprises, reste de **200,69 × 155,00 mm**. Le pied mesure toujours 155 × 155 mm.

## Bague et position de la carte

Le haut-parleur, ses trois fixations et la première reprise des fils audio descendent de 1,25 mm avec les six axes MG90S. Deux évidements locaux à fond arrondi dans la bague inférieure libèrent la carte et le fil du capteur DHT22. La profondeur est de 1,2 mm côté carte et de 1,6 mm côté capteur. Il reste respectivement 2,6 et 2,2 mm de hauteur sur le bord de 3,8 mm. L'outil laisse en place le volume du transducteur de Ø50 × 23,8 mm et les trois oreilles. La bague seule exportée forme un solide fermé de 57,90 × 54,51 × 3,80 mm, avec deux triangles incidents sur chaque arête du STL. [Bague d’essai, en millimètres](bague-inferieure-essai.stl)

Dans le repère monde initial de la scène, le centre de la boîte englobante de la Servo 2040 équipée se déplace de (+1,219 ; −0,638 ; −0,378) mm par rapport à la position actuelle. La réorientation autour de ce centre est de (+0,691 ; −0,468 ; −1,805) degrés, en angles extrinsèques X, Y, Z. La carte, ses fiches modélisées, ses fixations et leur visserie suivent ensemble cette transformation. Le côté Pi reste à sa hauteur actuelle.

## Cycle et jeux de surface

MuJoCo a rejoué le cycle sur la scène raccourcie avec les masses, les frottements et les consignes du prototype K. La tête porte sur quatre zones pendant les 120 relevés à une seconde d’intervalle, couple coupé. La levée initiale est de 12,14 mm. Le retour au neutre atteint 0,071 mm et 0,119°. Le contrôle de surface utilise les maillages et les 5 581 poses recalculées, dont 1 527 poses distinctes pour les 20 émotions et le « oui ». L’erreur d’élagage entre poses échantillonnées dans le calcul des minima est au plus de 0,001 mm. Les tolérances des composants et de l’impression restent à ajouter.

| Plus petit jeu observé en mm | Descente | Dodo posé | Réveil | Émotions et « oui » |
|---|---:|---:|---:|---:|
| Ensemble HP, bague et cosses ↔ mécanisme | 3,06 | 3,06 | 3,13 | 3,11 |
| Servo 2040 équipée ↔ mécanisme | 3,13 | 3,15 | 3,15 | 4,98 |
| Deux brins audio ↔ mécanisme | 3,45 | 3,50 | 3,42 | 3,26 |
| Fil DHT22 ↔ mécanisme | 5,85 | 6,42 | 6,18 | 5,65 |

Le balayage directionnel complet, traité séparément des émotions de l’Atelier, donne **3,09 mm** entre les fils audio et le bras S1. Le minimum côté HP se situe entre la chape haute S1 et le haut-parleur en dodo. La Servo 2040 équipée reste à 3,16 mm du gabarit HP et à 3,16 mm de son support. La bague garde 3,26 mm avec le fil DHT22. Pour le faisceau mobile Ø9 mm réglé à 167 mm à la bride, la borne inférieure tombe à **3,92 mm** côté cou, avec zéro pose impossible.

En fin de descente la chape basse S5 passe à **3,104 mm du Pi équipé**. L’essai à 1,50 mm donne 2,854 mm à cet endroit et celui à 2,00 mm donne 2,354 mm. Cette limite dépend directement de l’implantation du Pi et de S5.

## Limites pour la fabrication

Les boucles modélisées près du pivot (F2, Pi et JR) restent sous 40,17 mm de hauteur, gaine incluse. Le support de la Servo 2040, le plus bas des supports audio et carte déplacés, garde au moins 24,20 mm de séparation verticale avec ces tronçons. Cette borne utilise les hauteurs des arcs et des points de contrôle des courbes de Bézier pour toutes les rotations en lacet.

L'étude câble couvre les deux brins entre le MakerMind et la première reprise, le faisceau du cou, le trajet DHT22 et les fiches présentes dans le gabarit de la carte. Les derniers tronçons libres des cordons JR et de l’USB à la nouvelle position de la carte restent à recaler sur leurs sorties réelles. La rigidité de la bague en PLA et la reprise des pieds de fixation sur la jupe raccourcie restent à valider avant de distribuer une coque à imprimer. La scène d’essai déplace les supports comme des solides. Le ZIP de production conserve les pièces actuelles.

## Reproduire

Depuis la racine du dépôt, dans l’environnement Python des études avec MuJoCo, manifold3d et python-fcl, exécuter dans cet ordre. La scène, le gabarit combiné, le STL de la bague et les trajectoires sont créés dans `build/cycle-bague-k/variante-1.25/`.

```text
python pollen-diy/etudes/cablage-atelier-k/scene_bague.py
python pollen-diy/etudes/cablage-atelier-k/essai_bague.py --gain 1.25 --carte 1.219 -.638 -.378 --angles .691 -.468 -1.805 --poses build/cycle-bague-k/variante-1.25
python pollen-diy/etudes/cablage-atelier-k/faisceau_bague.py
```

[Mesures des jeux, du cycle et du faisceau](compactage-125.json)
