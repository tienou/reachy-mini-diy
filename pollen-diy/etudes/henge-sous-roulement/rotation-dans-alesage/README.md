# Traversée des fils du pied vers le corps

L’étude retient le boîtier du MG90S fixé au pied, axe vers le haut, palonnier solidaire du corps. Le Henge et la coupure générale Q1 sont dans le pied. Le format extérieur de 155 mm de côté est conservé. Le plateau reprend la forme d’ouverture du modèle Pollen, adaptée à l’alésage de 60 mm du roulement 6012ZZ.

![Passage des fils à travers le plateau](traversee-des-fils.png)

La [variante à trois passe-câbles intégrés](guides-moteur/README.md) rapproche les deux lignes d’alimentation à 16,12 mm de l’axe et le cordon du servo à 18,26 mm.

## Implantation étudiée

Le [document FreeCAD](Passage-central-MG90S-fixe.FCStd) contient le pied, les équipements et les trajets au repos. Masquer le pied et le Pi pour regarder à travers le plateau. JR 13 représente la traversée locale du cordon de lacet. Sa sortie du servo est une hypothèse de montage. Les fils en 3D représentent des enveloppes de gaine avec leurs diamètres propres.

| Tronçon | Rayon de passage au pivot | Jeu minimal au repos sur le trajet étudié | Longueur du trajet modélisé |
|---|---:|---:|---:|
| Henge vers alimentation du Pi 4 | 17,9 mm | 3,59 mm avec le pied | 230,6 mm |
| F2 vers Q2, alimentation des servos | 17,9 mm | 3,43 mm avec le couvercle | 186,5 mm |
| JR 13, sortie du moteur jusqu’au-dessus du plateau | 19,0 mm | 3,78 mm avec le plateau | Traversée seule |

Les longueurs sont mesurées entre les extrémités modélisées. La réserve de mouvement et les terminaisons restent à ajouter pour le câblage réel. Les composants de départ et d’arrivée sont exclus de la recherche de jeu pour leur propre fil. Le rayon du passage commande le déplacement latéral du fil quand le corps pivote.

## Comparaison des orientations

Le [dessin comparatif](passage-central.png) représente un gabarit cylindrique indépendant de Ø9 mm sur 15 mm de traversée. Avec le servo fixé au pied, ce gabarit se loge à 16,2 mm de l’axe avec 3,19 mm de jeu. Avec le boîtier entraîné par le corps, il se loge à 20,1 mm avec 3,12 mm de jeu. À implantation identique du Pi, le boîtier tournant passe à 2,94 mm du Pi. La comparaison porte sur ces deux implantations.

## Dodo et réveil

Avec le pied d’étude rehaussé de 21 mm par rapport au pied de référence, en plus de la rehausse du corps déjà présente, l’encombrement endormi est de 155 × 200,66 × 274,61 mm, antennes comprises. Les six biellettes Pollen sont dans la scène. Les quatre zones d’appui de la coque sont chargées à chacun des 120 relevés de repos sans couple. Au réveil, l’écart au neutre atteint 0,063 mm et 0,113°. La borne inférieure calculée entre le Pi et la biellette nº 2 est de 3,09 mm à la descente et de 3,39 mm au réveil.

## Points ouverts avant impression

Le passage F1 vers Q1 à 3 mm reste à résoudre. L’essai qui déplace F1 sur le flanc de Q1 n’a trouvé aucune implantation à plat sur la grille examinée avec les autres trajets en place. À +20 mm, le calcul retrouve des chemins pour les deux alimentations centrales mais échoue aussi entre le déclencheur PD et F1. La rehausse minimale de l’ensemble câblé reste donc indéterminée.

La longueur de boucle sur toute la rotation du corps, le raccord complet JR 13 jusqu’à la Servo 2040, les liaisons de données et les fils optionnels (jack, voyant et capteurs) demandent une vérification avec cette implantation. Le cycle de sommeil seul sollicite très peu la rotation du corps. Les supports définitifs de fixation et la tenue physique du câblage restent à qualifier. Les [mesures et trajectoires](mesures.json) documentent la configuration étudiée.

[Étude suivante avec le Pi 4 sous la Servo 2040, le MakerMind à plat et les fils guidés près du moteur](flanc-moteur/README.md).
