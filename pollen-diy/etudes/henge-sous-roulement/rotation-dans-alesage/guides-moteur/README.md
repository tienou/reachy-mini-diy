# Passe-câbles du MG90S de rotation

Les trois guides font partie du plateau fixe du pied d’étude +21 mm. Deux gorges superposées, ouvertes dans des directions différentes, reçoivent chaque gaine par le côté. Les fils peuvent coulisser dans les gorges. Il reste environ 0,48 mm entre chaque gaine nominale centrée et la paroi de son guide. Le montage réel devra confirmer l’insertion latérale et le comportement des fils multiconducteurs.

![Coupe des guides et du boîtier du MG90S](guides-moteur.png)

| Fil | Distance à l’axe, au centre du guide | Jeu minimal sur la section de fil modifiée, au repos et hors son guide |
|---|---:|---:|
| Henge vers le Pi 4 | 16,12 mm | 3,98 mm avec le boîtier du MG90S |
| F2 vers Q2 (alimentation des servos) | 16,12 mm | 3,79 mm avec le boîtier du MG90S |
| JR 13, tronçon local du servo | 18,26 mm | 3,18 mm avec le plateau |

Pour JR 13, la sortie du moteur est un point de départ nominal. La section guidée du câble garde 9,75 mm avec le boîtier du moteur. Le minimum de la dernière colonne exclut le boîtier qui porte le départ. La fiche du canal 13 et le brin libre complet ne sont pas inclus dans cet essai.

## Vérification mécanique

Le plateau exporté en STL forme un seul maillage fermé, de 11 928 triangles. Les guides ajoutés gardent au minimum 3,12 mm avec le roulement et 3,02 mm avec le boîtier du MG90S. Sur les poses du cycle simulé, la borne de jeu aux pièces mobiles la plus faible est de 10,85 mm avec le palonnier, à la descente, au repos et au réveil. Sur les poses de rotation du corps échantillonnées tous les degrés entre les limites du modèle (±160°), cette borne est de 10,81 mm. Cette plage est celle du modèle numérique.

## Boucles libres au-dessus du plateau

Les essais de boucle géométrique portent sur les deux lignes d’alimentation. La rotation s’applique progressivement à partir de la sortie du guide. Les formes qui passent s’écartent légèrement du moteur au-dessus du plateau. Les gaines ont été vérifiées sur les maillages des obstacles et l’une par rapport à l’autre dans les positions étudiées. Le composant qui porte la terminaison de chaque ligne est exclu du calcul de jeu de son propre fil.

| Pose échantillonnée | Jeu du fil du Pi avec les pièces | Jeu du fil des servos avec les pièces | Jeu entre les deux brins libres |
|---|---:|---:|---:|
| −90° | ≥ 5,00 mm | 3,42 mm | 4,74 mm |
| +90° | 4,97 mm | 3,42 mm | 5,32 mm |

Plusieurs formes de boucle ont été nécessaires. Le brin libre du Pi demande jusqu’à 32,25 mm de parcours supplémentaire parmi les formes retenues. Ces résultats ne démontrent pas qu’une même longueur de fil adopte spontanément ces formes entre les poses. La rigidité de la gaine, le rayon de courbure réel, le stockage du mou et le retour sans coincement restent à qualifier. F1 vers Q1 reste une liaison à résoudre dans le pied fixe.

[Assemblage FreeCAD au repos](Pied-guides-MG90S.FCStd) · [STL du plateau d’étude](Prototype-plateau-guide.stl) · [Trajets et contrôles](mesures-guides.json)
