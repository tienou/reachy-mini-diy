# Haut-parleur horizontal, cartes empilées et faisceau central

La [révision avec les fixations et les contrôles du faisceau](fixations/) succède à cette étude de placement. Le fichier FreeCAD inclut la jupe, les trois brides et les boucles au neutre. Les mesures de la présente page décrivent le placement initial.

[Ouvrir l’étude dans FreeCAD](Implantation-HP-horizontal.FCStd). L’assemblage contient les six MG90S du cou, les six biellettes en position de dodo, le haut-parleur et sa bague, une réserve pour ses deux cosses, la Servo 2040 et le Pi 4. Le Henge reste dans le pied. Les câbles des cartes sont montrés sur la traversée qui a été redessinée. L’étude utilise le pied +21 mm et un compartiment allongé de 1 mm sur sa jupe, sous le mécanisme.

![Profil](empilage.png)

## Encombrement

Les deux cartes sont horizontales. Le Pi 4 occupe l’étage inférieur. La Servo 2040 se place au niveau des moteurs, avec 15,32 mm entre ses volumes équipés et ceux du Pi 4. Les deux cartes sont décalées latéralement d’environ 12 mm entre les centres de leurs enveloppes équipées. Les deux cartes seules passent dans le compartiment initial. Pour le haut-parleur horizontal, l’implantation retenue ajoute 1 mm au corps. L’essai à hauteur initiale donne 3,005 mm sur une sélection de poses, une marge insuffisante pour conclure avec la précision du contrôle. Le cycle de dodo et de réveil provient du montage à six biellettes. Le calcul déplace les maillages sur les poses enregistrées. Les jeux mesurés concernent la géométrie, sans essai physique de rigidité ni de refroidissement.

Le modèle officiel Pollen contient une membrane dont la normale est verticale. Dans la scène DIY initiale elle était inclinée de 20,9°. La nouvelle pose conserve le gabarit cylindrique MakerMind de Ø50 × 23,8 mm et sa bague. Pour les deux cosses, le calcul ajoute une réserve latérale de deux languettes de 4,2 × 3 mm de section avec départs de fils de Ø2,6 mm. Les départs atteignent 39 mm de rayon depuis l’axe du haut-parleur. Les cotes réelles des cosses, des soudures et le chemin jusqu’à la carte audio restent à contrôler. La géométrie locale de l’aimant est couverte par le cylindre.

## Dodo et réveil avec les six biellettes Pollen

Le modèle MuJoCo intègre les deux cartes équipées, le plateau de guidage, la paroi allongée et le haut-parleur horizontal. Les distances sont vérifiées sur les maillages, avec une borne de déplacement sur les poses intermédiaires enregistrées. Le point le plus proche du haut-parleur est le fil optionnel DHT22 à 3,116 mm observés (borne de 3,086 mm). Le bras S3 passe à 3,136 mm au réveil. Pour les deux cartes équipées, la borne est de 3,13 mm ou davantage au cours des trois phases.

Les 120 relevés à une seconde d’intervalle en dodo retrouvent chacun quatre zones en contact avec la coque, couple moteur coupé. Le réveil retrouve le neutre à 0,063 mm et 0,113°. La hauteur en dodo atteint 275,61 mm, la largeur 155,00 mm et la profondeur 200,66 mm avec les antennes entières.

[Mesures de l’empilage et du mouvement](mesures-empilage.json).

## Passage au ras du moteur fixe

![Comparaison à la même échelle](avant-apres.png)

| Gaine | Centre du fil à l’axe | Distance de la gaine au flanc fixe dans le guide |
|---|---:|---:|
| Alimentation du Pi 4 | 10,86 mm | 0,95 mm |
| Alimentation servos | 11,21 mm | 0,95 mm |
| JR 13 | 8,65 mm | 1,15 mm |

Les guides latéraux appartiennent au plateau. De la matière a été retirée à l’intérieur de la traversée, en protégeant les deux portées de vis. Le STL d’étude forme un seul maillage fermé. Le calcul garde plus de 3,13 mm entre les guides et le roulement. Les deux fils d’alimentation gardent entre eux au moins 3,39 mm dans leurs trajets nominaux. Le guidage laisse le brin supérieur libre. Avec un brin figé au-dessus du guide, F2 vers Q2 rencontre le Pi au cours d’un balayage entre −90° et +90°. Le trajet USB-C vers le Pi a été retrouvé au repos avec le nouveau connecteur. La déformation de la boucle, sa longueur et le raccord JR 13 à la carte restent à valider sur cette version.

[STL d’étude du plateau](Prototype-plateau-flanc.stl). La fixation définitive du haut-parleur, les entretoises, le trajet complet de tous les fils et la validation physique conditionnent un jeu imprimable pour l’assemblage entier.
