# Dodo à quatre appuis avec le Henge à plat

Le pied conserve ses **155 × 155 mm**. Dans le modèle MuJoCo, antennes et vis comprises, le robot endormi mesure **155,0 × 155,0 × 299,6 mm**. La tête s’incline de 19° et se pose sur quatre petites portées sous le rebord du corps. Les biellettes de 105 mm et les deux tiges d’antenne entières sont conservées.

![De gauche à droite, Reachy éveillé, posé sur ses quatre appuis puis revenu à sa pose initiale.](fermeture-interieure.png)

## Pièces à imprimer ensemble

| Ensemble | STL | Modification |
|---|---|---|
| Corps | [Coque supérieure](../corps-interieur/corps-fermeture.stl) | Quatre portées à gousset rejoignent directement la paroi intérieure. |
| Tête | [Arrière](../corps-interieur/tete-fermeture.stl) et [façade](../corps-interieur/facade-fermeture.stl) | Tablettes pour les attaches hautes, œillet de faisceau et passages arrondis sous la tête. Les ouvertures se voient par en dessous. |
| Cou et œil | [Cou](../corps-interieur/cou-fermeture.stl) et [support caméra](../corps-interieur/camera-fermeture.stl) | Six logements de rotule conservés. Le passage du câble et les dégagements pour les chapes sont intégrés aux pièces. L’OV4689 reste dans l’œil. |
| Électronique | [Selle Henge](../corps-interieur/selle-fermeture.stl) et [berceau du haut-parleur 5 W](../corps-interieur/berceau-fermeture.stl) | Le convertisseur se loge au-dessus de la Servo 2040. Une colonne du berceau reçoit le collier inférieur du faisceau. |
| Servo 2040 | [Platine avec passage USB dégagé](../corps-interieur/platine-servo-fermeture.stl) | L’ancien œillet central est arasé au bord du cadre. Les trous de fixation et les deux œillets pour les fils des servos gardent leur position. |

Réutiliser les [porte-antenne droit](../corps-interieur/porte-antenne-droit.stl) et [gauche](../corps-interieur/porte-antenne-gauche.stl), [leurs deux brides](../corps-interieur/bride-antenne.stl), le toit à quatre micros et la platine existante du Pi 4. Les STL sont en millimètres dans le repère d’assemblage. Dans le trancheur, poser chaque pièce sur le plateau après l’avoir orientée.

## Montage et câblage

1. Poser le Henge à plat sur ses deux traverses. Ses extrémités suivent l’axe avant–arrière et sa nervure inférieure se loge dans la rainure. Fixer la selle sur les deux plots existants. Passer deux colliers de 2,5 mm dans les gorges sous la selle. Placer les verrous du côté **Y négatif**, opposé à la boucle USB. L’entrée d’alimentation part vers l’arrière, la sortie vers l’avant. Le gabarit vérifié mesure 64 × 38 × 19 mm, avec une enveloppe de 70 × 16 × 20 mm pour les extrémités.
2. Visser le cou par le dessous sur les deux tablettes intérieures avec quatre vis adaptées au plastique de Ø2,5 mm. Les trous de passage mesurent 2,8 mm, les avant-trous 2,1 mm et les tablettes 3,8 mm d’épaisseur. Vérifier la longueur utile sur l’impression. Les six attaches remontent de 34 mm et reculent de 12 mm dans la tête.
3. Marquer **160 mm de longueur libre** sur le faisceau USB souple, de diamètre extérieur maximal **9 mm**. Le premier repère arrive à l’œillet du berceau du haut-parleur, le second à l’œillet de la paroi arrière de la tête. Dans le repère des STL, les centres du câble à ces points sont respectivement **(−22, 38, 81)** et **(−25, −0,4, 232) mm**. Laisser la boucle se former du côté Y positif, libre entre les deux colliers. Tête éveillée, à 120 mm de hauteur dans le repère des STL, viser le passage du centre du câble à X = −25,4 et Y = +32,6 mm. Prévoir en plus les longueurs jusqu’aux connecteurs.
4. La nappe de la reSpeaker reste fixée dans la tête avec son guide existant. Le faisceau USB assure le passage mobile entre la tête et le corps. Dans le trajet calculé, son axe atteint un rayon minimal de **10,72 mm**. Utiliser un câble dont le rayon de courbure dynamique autorisé est compatible. Pour un câble plus raide, revoir le trajet avant motorisation.
5. Présenter le montage à la main avant la mise sous tension. Descendre et relever la tête en observant la boucle, les chapes, les têtes de colliers et les quatre zones d’appui. Les écarts simulés dépendent du serrage et de la souplesse réelle des câbles.

## Vérification reproductible

Depuis la racine du dépôt, avec les dépendances du simulateur, SciPy, Pillow et manifold3d installées, exécuter dans cet ordre.

```sh
python corps-interieur/fermeture.py
python simulation/fermeture_interieure.py
python simulation/verifier-fermeture.py --trace cycle-dodo.npz --image cycle-dodo.png
python corps-interieur/verifier_fermeture.py cycle-dodo.npz
python simulation/verifier-appui.py
```

Le premier contrôle enregistre la descente et la remontée au pas physique de 1 ms, avec une pause de 120 secondes simulées sur les appuis. Les quatre charges minimales sont **0,74 / 0,72 / 1,08 / 1,05 N**. Le couple des neuf actionneurs est nul. Les antennes gardent **5,57 mm** entre elles au repos. Au réveil, les quatre contacts se libèrent et le centre de la tête revient à **0,36 mm** de sa position initiale. Avec une portée désactivée, le contrôleur maintient les servos actifs.

| Éléments contrôlés | Jeu minimal calculé |
|---|---:|
| Cou ↔ Henge | 21,96 mm |
| Coque de tête ↔ Henge | 4,83 mm |
| Chapes et biellettes ↔ Henge | 3,93 mm |
| Faisceau USB ↔ Henge / colliers du Henge | 4,18 / 3,71 mm |
| Faisceau USB ↔ cou / biellettes | 3,05 / 3,03 mm |
| Chapes et biellettes ↔ coque de tête / support caméra | 3,19 / 3,26 mm |
| Chapes et biellettes ↔ coque du corps | 2,84 mm |
| Faisceau USB ↔ platine imprimée / enveloppe de la carte Servo 2040 équipée | 7,16 / 4,00 mm |
| Faisceau USB ↔ guide du berceau / coque du corps | 1,40 / 1,47 mm |
| Nappe fixe des micros ↔ support caméra / cou | 3,22 / 6,81 mm |

La vérification CAO utilise les maillages imprimables, les biellettes Ø3 mm, leurs chapes Ø8 mm et des enveloppes de fils et de colliers. Elle évalue le jeu sur la descente et la remontée. Les masses sont estimées, la boucle suit une trajectoire prescrite et l’essai sur le robot physique reste à faire.
