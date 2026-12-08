# Montage du DHT22 · contre-plaque révision 2

Sur le prototype à coque Pollen, le cordon du capteur passe sous la zone balayée par les fixations M2 du bras S3. Les connecteurs restent aux mêmes emplacements. Le montage étudié utilise le MG90S S3, l’adaptateur de 40 mm à 60°, les perçages de palonnier à ±9 mm et la cassette DHT22 déportée.

1. Imprimer **une** des deux contre-plaques du dossier `communes`, suivant la présence de la retenue radar. Les deux pièces comportent la même encoche côté S3.
2. Présenter le fil entre les GPIO du Pi et la cassette du capteur. Reproduire le trajet rouge sur les [vues de dessus et de côté à l’échelle 1](plan-dht22.svg). Sur les deux vues, la croix repère le centre de l’axe du servo S3. La longueur de l’axe modélisé du fil est de 80,8 mm entre les extrémités. Prévoir séparément la longueur nécessaire aux terminaisons du câble réel.
3. Vérifier le routage à blanc, alimentation moteurs coupée, puis sur un premier cycle lent. Le diamètre extérieur modélisé du cordon est de **2,4 mm**. Contrôler en particulier le couloir entre le boîtier S3 et la platine. Un fil plus épais, une boucle de mou ou du jeu dans son maintien peuvent y provoquer un frottement.

## Jeux nominaux dans la maquette

| Surfaces | Descente | Réveil |
| --- | ---: | ---: |
| Fil DHT22 et fixations M2 de S3 | 6,76 mm | 6,64 mm |
| Contre-plaque et fixations M2 de S3 | 3,17 mm | 3,14 mm |
| Fil et boîtier du MG90S S3 | 0,75 mm | 0,75 mm |
| Fil et platine Henge / Servo 2040 | 0,82 mm | 0,82 mm |
| Fil et contre-plaque | 1,31 mm | 1,31 mm |

Le calcul utilise les surfaces des pièces et une enveloppe du fil formée de capsules. Sur les 516 poses de la descente et les 1 833 poses du réveil, la tolérance de recherche des minima mobiles est de 0,03 mm. Les bornes inférieures les plus faibles sont de **6,605 mm** entre le fil et les M2 et **3,114 mm** entre la contre-plaque et les M2. La portion de fil déplacée passe à au moins 3,37 mm de l’adaptateur S3 sur ces poses. Le fil voisin le plus proche au neutre est celui qui repart du GPIO vers le cou, à 1,23 mm de la portion déplacée. Ces calculs portent sur la trajectoire nominale du fil dans le torse. La souplesse du cordon et les tolérances d’impression se vérifient sur le montage réel.

## Rigidité de la contre-plaque

L’encoche retire 214 mm³, soit environ 0,86 % de la plaque avec retenue radar et 0,87 % de la plaque sans cette retenue. Chaque STL relu contient un seul solide. Les six portées de fixation et la matière contrôlée autour de leurs avant-trous sont conservées.

Le calcul élastique compare les deux géométries sous six chargements de 10 N, suivant X, Y et Z, à la fixation S3 ou au siège du haut-parleur. Cinq autres points de fixation sont bloqués. Pour la plaque avec retenue, les pas de maillage essayés sont de 1,15, 0,85 et 0,70 mm. La variante sans retenue a également été calculée au pas de 0,70 mm. La plus forte baisse de raideur est de **4,2 %**. Au pas le plus fin, sous 10 N en Z à la fixation S3, la flèche passe de **0,751 à 0,766 mm**. Le modèle suppose un PLA élastique isotrope de 1,5 GPa. Les résultats étayent la comparaison des formes. La résistance entre couches, la fatigue et la flèche réelle dépendent de la pièce imprimée et de sa fixation.

## Dodo et réveil

Avec le fil représenté et la plaque encochée, les quatre zones d’appui restent en contact aux 120 relevés à une seconde d’intervalle pendant le dodo, couple moteur coupé. Au réveil, l’écart final au neutre est de 0,058 mm et de 0,11°. Ce cycle a été rejoué pour la branche S3 avec biellette Pollen. Il ne qualifie pas les six chapes AliExpress.

[Résultats détaillés](mesures.json) · [Coordonnées du passage](fil-dht22.json)
