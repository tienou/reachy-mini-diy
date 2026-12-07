# Où guider les câbles du Reachy DIY

La revue couvre les 35 branches du plan de câblage, les conducteurs représentés en faisceaux et les liaisons physiques supplémentaires ci-dessous. Elle correspond à la coque Pollen équipée du Pi 4, de la Servo 2040 et des neuf MG90S.

Les STL intègrent quatre guides de cordons MG90S et quatre retenues pour les deux branches de l’alimentation moteurs, l’USB du Pi 4 vers la Servo 2040 et le radar optionnel. Le guide de montage indique quelle contre-plaque imprimer selon l’équipement choisi.

## Lire les chiffres

Chaque longueur mesure la polyligne 3D entre les sorties de raccordement, en millimètres arrondis. Ce sont des longueurs de trajet, à compléter par les raccords aux fiches, le mou de maintenance et, pour les liaisons de tête, la portion commune dans le cou. Ne pas les utiliser comme longueurs de coupe. Les coordonnées sont en millimètres dans le repère du robot au neutre.

Le jeu fixe est une borne calculée entre l’enveloppe extérieure nominale du câble et les pièces de la scène au neutre. G indique le contrôle sur grille de 1,5 mm et M le contrôle sur maillages. Les trajets S3 et voyant sont contrôlés directement sur les maillages. Le bilan du cycle inclut leurs approches vers les deux connecteurs et le déplacement relatif du plateau. Le jeu fixe et la distance à la biellette en mouvement sont deux mesures distinctes. Les résultats dodo/réveil figurent dans [le rapport des six cordons](mesures-clips-mg90s.json). Les mesures en mouvement des quatre retenues figurent dans [le contrôle des retenues](mesures-retenues-cablage.json). La tenue mécanique des clips et le rayon de courbure des cordons livrés se vérifient sur les pièces imprimées.

## Alimentation, façade et commande

| Liaison | Trajet (mm) | Jeu fixe (mm) | Décision | Emplacement et raison |
|---|---:|---:|---|---|
| Entrée USB-C PD → F1 | 4 | 1,18 G | Conserver la cartouche | La portion entre les sorties de raccordement est très courte. Immobiliser la cartouche par sa bride et laisser l’accès aux cosses de F1. |
| Sortie F1 → interrupteur électronique Q1 | 76 | 0,76 M | Retenue démontable à étudier | Placer une retenue du côté fixe après la réserve de démontage du Phonocar. Laisser la platine sortir sans tirer sur les cosses. |
| Q1 → entrée 20 V du Henge | 121 | 0,87 G | Soulager les soudures | Reprendre la paire à proximité du Henge sur la platine qui porte le convertisseur. Garder la boucle de torsion si la liaison traverse deux parties mobiles l’une par rapport à l’autre. |
| Henge 5 V → fusible moteurs F2 | 207 | 1,06 M | Conserver le passage et le mou | Utiliser le bas de l’ouverture côté Y positif. Une retenue sur le côté fixe peut guider l’entrée dans le passage. Garder la traversée et le retrait de F2 libres. |
| Sortie F2 → interrupteur moteurs Q2 | 326 | 0,36 M | Clip de puissance intégré | Poser la paire dans le clip de la contre-plaque. Conserver assez de mou pour sortir la platine à fusible. |
| Q2 → bornier EXT de la Servo 2040 | 352 + 8 | 0,63 M | Clip de puissance sur la contre-plaque | Suivre la coque puis incurver la paire vers EXT. Jeu avec la coque en mouvement de 3,35 mm. Sur le trajet libre, le gabarit d’entrée garde 4,91 mm. À 6,36 mm du raccord électrique, le jeu est de 3,18 mm. |
| Henge → entrée USB-C 5 V du Pi 4 | 134 | 0,78 G | Retenue côté Pi à étudier | Reprendre la gaine sur le support du Pi avant la fiche coudée. Laisser la place pour débrancher le Pi et préserver le rayon de sortie réel de la fiche. |
| Bascule arrière → commande Q1 | 97 | 0,83 G | Retenir au départ si nécessaire | Laisser la bascule démontable. Un point de reprise de la paire de commande derrière la façade suffirait si ses fils tirent sur les bornes. |
| Voyant arrière → Henge | 189 | 0,86 M | Option | Contourner le plateau avec au moins 3,50 mm au dodo et au réveil. Suivre les trois repères du plan, puis remonter au Henge. Garder la résistance côté façade. |
| Jack arrière → sortie audio du Pi | 69 | 0,85 G | Option | La bague tient l’embase. Une reprise légère du câble blindé derrière la façade est utile si ses soudures portent le poids du cordon. Éloigner ce trajet des départs moteurs. |
| GPIO du Pi → commande Q2 | 159 | 0,59 G | Partager un guide de signaux si nécessaire | Reprendre le signal près de Q2, à l’écart du bornier de puissance. La résistance de rappel se monte au niveau de la commande. |

## USB, audio et signaux entre le Pi et le cou

| Liaison | Trajet (mm) | Jeu fixe (mm) | Décision | Emplacement et raison |
|---|---:|---:|---|---|
| Pi USB → Servo 2040 | 196 + 9 | 0,67 M | Selle à collier intégrée | La fiche coudée fait sortir le fil sur son flanc vers les connecteurs JR. Le berceau de la contre-plaque reprend la gaine Ø3,4 mm. Passer le collier de 2,5 mm, positionner le fermoir comme indiqué dans la notice et préserver l’accès aux fiches. |
| Pi USB → reprise du cou, Flex audio | 130 | 1,45 G | Utiliser la bride du cou | Soulager la fiche du Pi sur le côté fixe et conserver la réserve de longueur jusqu’à la bride. Vérifier la souplesse avec le second câble USB monté. |
| Pi USB caméra → reprise du cou | 124 | 0,59 G | Reprise sur le côté fixe | Retenir la gaine sur le trajet fixe avant son entrée dans le cou. Vérifier le diamètre combiné avec l’USB Flex avant de choisir un guide commun. |
| GPIO → reprise du cou, capteurs de tête | 181 | 0,87 G | Utiliser la bride commune | Grouper les conducteurs de signaux sur la branche fixe avant leur entrée dans le toron. Prévoir assez de mou pour les options réellement montées. |
| Haut-parleur MakerMind → reprise du cou | 126 | 0,74 M | Pontet HP existant | Utiliser son petit pontet sur la contre-plaque pour maintenir la paire près du HP. Laisser un peu de mou entre le collier et les deux cosses. |

## Neuf cordons de servomoteurs

| Liaison | Trajet (mm) | Jeu fixe (mm) | Décision | Emplacement et raison |
|---|---:|---:|---|---|
| JR 1 → servo S1 | 155 | 0,37 M | Guide intégré | Poser le cordon de côté dans le nouveau guide de la platine Henge / Servo 2040. |
| JR 3 → servo S2 | 204 | 0,64 M | Guide intégré | Poser le cordon dans le nouveau guide de la coque inférieure. Garder sa remontée libre en sortie du guide. |
| JR 5 → servo S3 | 151 | 0,57 M | Garder le trajet libre | Le cordon longe le flanc intérieur avec au moins 3,00 mm par rapport à la coque sur le cycle. Suivre les trois repères du plan de pose. |
| JR 7 → servo S4 | 159 | 0,60 M | Garder le trajet libre | Les placements essayés du côté de S3 et S4 rapprochent une retenue des boîtiers moteurs ou des fils voisins. |
| JR 9 → servo S5 | 146 | 1,25 M | Guide intégré | La branche contourne le plateau avec au moins 3,92 mm sur le cycle étudié. |
| JR 11 → servo S6 | 128 | 0,88 M | Guide intégré | Suivre la gorge sous la nervure arrondie. S6 garde 3,47 mm avec la contre-plaque, 3,16 mm avec le Henge, 4,04 mm avec sa connectique et au moins 3,45 mm avec le haut-parleur pendant le cycle. Le point fixe le plus proche est sur la platine Henge / Servo 2040. |
| JR 13 → servo de lacet | 182 | 3,12 M | Conserver le canal | Le canal dédié traverse la platine et le plateau. Laisser la réserve de torsion entre pied et corps et garder la tête d’un éventuel collier hors du roulement. Borne de 3,11 mm au cours du cycle. |
| JR 15 → reprise du cou, antenne gauche | 74 | 0,34 G | Utiliser la reprise basse | Guider le cordon côté Servo 2040 puis le faire entrer dans la gaine du cou. Une fixation au milieu de la boucle réduirait la liberté de la tête. |
| JR 17 → reprise du cou, antenne droite | 53 | 0,95 G | Utiliser la reprise basse | Faire entrer le cordon dans la gaine avec celui de l’antenne gauche. Préserver l’accès individuel aux fiches JR du contrôleur. |

## Capteurs du corps, tous optionnels

| Liaison | Trajet (mm) | Jeu fixe (mm) | Décision | Emplacement et raison |
|---|---:|---:|---|---|
| GPIO → DHT22 | 81 | 0,85 G | Sortie de poche existante | Utiliser la sortie du couvercle sous le capteur. Si les trois fils pèsent sur ses broches, les retenir sur la paroi sous la poche et dégager la grille. |
| GPIO → LTR-303 | 103 | 0,93 G | Option, guider derrière le module | Utiliser le dégagement latéral de la prise. Un petit guide sur la face intérieure du flanc suffit si le câble revient devant le capteur ou tire sur sa prise. |
| GPIO → radar LD2450 | 242 | 0,76 M | Clip sur la contre-plaque avec option | Poser le câble dans le petit clip. La variante sans radar conserve les autres retenues. |

## Distribution dans la tête

| Liaison | Trajet (mm) | Jeu fixe (mm) | Décision | Emplacement et raison |
|---|---:|---:|---|---|
| Jonction tête → carte Flex, USB audio | 21 | 0,99 G | Soulager la prise de la Flex | Reprendre la gaine sur une pièce solidaire de la carte. Garder libre la sortie de sa fiche et l’accès à la nappe des micros. |
| Jonction tête → caméra du grand œil | 67 | 0,86 G | Utiliser le support caméra | Maintenir la gaine avant le connecteur côté monture. Éviter qu’un mouvement du faisceau tire sur la petite prise ou déplace l’optique. |
| Jonction tête → gyroscope GY-521 | 58 | 0,85 G | Option, reprise côté platine | Guider les fils I²C le long de la pièce qui porte le module. Ajouter une petite retenue seulement si le connecteur réel bouge. |
| Jonction tête → lecteur NFC, Grove | 69 | 0,88 G | Option, reprise indépendante | Reprendre le câble Grove sur le support du lecteur avant son connecteur. Le coaxial d’antenne a son propre chemin sous le toit. |
| Jonction tête → servo d’antenne gauche | 52 | 0,91 G | Guider sur la partie fixe | Maintenir le fil côté boîtier du MG90S et le tenir hors du moyeu et de la tige quand elle se replie. |
| Jonction tête → servo d’antenne droite | 73 | 0,87 G | Guider sur la partie fixe | Même principe du côté droit. Tester le repli de cette antenne avec la fiche et le cordon montés. |
| Jonction tête → sortie SPK de la Flex | 12 | 0,87 G | Conserver le court raccord | La paire rejoint le toron tout près de la carte. Utiliser la reprise côté tête et laisser le connecteur audio accessible. |

## Liaisons et conducteurs qui demandent un contrôle distinct

| Élément physique | Guidage à prévoir | Limite de la vérification |
|---|---|---|
| Cordon externe du chargeur ou de la batterie USB-C PD | La cartouche vissée reprend la fiche à la façade. Garder la prise accessible et laisser la gaine sortir dans l’axe. | La longueur, le poids et l’effort d’arrachement du cordon externe dépendent de la source utilisée. |
| Retours de masse et distribution en étoile | Accompagner chaque aller de puissance par son retour jusqu’à son point de distribution. Garder le retour EXT− de la Servo 2040 sur la branche moteurs et découpler mécaniquement les soudures. | Le plan représente des enveloppes de branches. Ajouter la section réelle des retours et des épissures au contrôle de remplissage avant de fermer un pontet. |
| Cosses des fusibles, soudures des Pololu, résistance de rappel de Q2, résistance de LED et éventuel rappel du DHT22 | Reprendre la gaine de part et d’autre des connexions démontables lorsque possible. Garder les platines à fusibles extractibles et les soudures sans traction. | Les queues de composants, cosses isolées et courtes épissures ne sont pas toutes décrites par un trajet 3D individuel. |
| Boucle de torsion pied/corps | Maintenir chaque extrémité sur la pièce qui la porte. Laisser la partie qui se tord libre dans la traversée. Une retenue sur le roulement gênerait le lacet. | JR 13 garde au moins 3,11 mm sur le cycle étudié. Contrôler le mou de l’ensemble des conducteurs branchés au montage. |
| Faisceau mobile Ø9 mm du cou, options incluses | Reprise basse et bride réglable côté tête. Régler à 165 mm jusqu’au centre de la bride, tête soutenue au maximum. Laisser fléchir le tronçon entre les deux reprises. | Rayon local calculé de 4,94 mm à la descente. Mesurer le diamètre équipé et le rayon dynamique admissible des deux USB. Un clip intermédiaire raccourcirait la boucle mobile. |
| Nappe FPC 24 contacts entre la Flex et les quatre micros | Conserver le guide dans la tête et la retenue aux extrémités. Garder les verrous accessibles et pouvoir ouvrir le toit sans tirer la nappe. | Une nappe plate demande un appui large et lisse. Un collier sur son milieu imposerait un pli local. |
| NFC optionnel, coaxial entre lecteur et antenne sous le toit | Reprendre séparément le coaxial et le Grove sur des pièces solidaires de la tête. Laisser une petite réserve pour débrancher le connecteur coaxial dans son axe. | Le Grove est déjà compté dans les 35 branches. Le coaxial dispose d’un modèle séparé. Sa tenue à l’arrachement se vérifie avec le lecteur installé. |
| Fiches USB, petit connecteur caméra, raccord du haut-parleur, prises JR et sorties de capteurs | Reprendre les gaines en amont et laisser les derniers millimètres accessibles pour brancher et démonter. Le XIAO monté sur la Flex ne demande pas de cordon supplémentaire entre les deux cartes. | Les positions de sortie des fiches et les enveloppes des branches sont modélisées. Vérifier la longueur rigide de chaque surmoulage et présenter les connecteurs réels avant de serrer. |

[Schéma électrique](schema-cablage.svg) · [Plan de passage en coupe](plan-passages.svg) · [Positions des guides MG90S](clips-cordons-mg90s.png)
