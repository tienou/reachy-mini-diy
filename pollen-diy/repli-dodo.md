# Dodo Pollen, repli des antennes et gestes du Reachy DIY

La fermeture qui ressemble au robot filmé s’obtient en inclinant la tête vers l’avant pendant la descente. Dans la dernière scène, le milieu de la tête reste à **moins de 0,15 mm** du milieu du corps en vue de face pendant le dodo. Les deux yeux sont masqués au repos. Cette scène reste une étude mécanique. La bêta Windows 0.1.0-beta.10 permet de choisir **Modèle 3D → Dodo Pollen · prototype** et de rejouer le réveil puis le dodo en tournant autour du robot.

![Trois robots à la même échelle, de face puis de profil](comparaison-fermeture.png)

## Ce que montre la vidéo

La vidéo de 8,87 s commence avec le robot endormi. Entre 2,40 et 2,70 s, les yeux réapparaissent au-dessus du corps. À 3,00 s, le cou est dégagé. Pour le retour au dodo, les deux yeux sont encore découverts à 7,60 s. À 7,80 s, seuls leurs bords supérieurs restent visibles. À 8,05 et 8,60 s, le dessus de la tête est bien visible, les yeux ont disparu et un fin joint arrondi reste perceptible de face. Les antennes se replient aussi. Cette caméra unique décrit l’apparence de la fermeture. Le contact intérieur et la profondeur s’étudient sur la CAO. [Vidéo Reddit fournie](https://v.redd.it/eei3wvsj96qf1)

Le SDK demande une pose de sommeil d’environ 24° de tangage. Dans le modèle Pollen de référence, après stabilisation à couple nul, le tangage est d’environ 20°. En vue orthographique de face, le grand verre est alors masqué et environ 8 % du petit reste visible. Le point de vue du clip est légèrement plongeant. [Commande officielle](https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/daemon/backend/abstract.py#L1218)

## Centrage de la tête

L’image centrale montre le premier essai incliné. La tête y dérivait de **7,72 mm** par rapport au corps après deux minutes. À droite, les deux demi-coques permettent de calculer les bords gauche et droit de la tête. Le même calcul sur la coque du corps donne son axe médian. Le point de vue et l’échelle sont identiques.

La nouvelle scène calcule l’appui sur 32 secteurs du chant, dérivés des STL. Les contacts de la tête utilisent l’enveloppe convexe de ses deux demi-coques. Les consignes des six moteurs du cou sont symétriques pendant la descente, puis une dernière consigne assied la tête avant la coupure. L’écart mesuré vaut **0,139 mm à la coupure**, **0,147 mm au maximum** sur 121 poses et **0,134 mm après 120 secondes**. Les quatre quadrants du corps restent chargés aux 120 relevés. La tête garde environ **20,4° d’inclinaison vers l’avant** et **0,22° de roulis**. L’intersection mesurée des deux coques de tête et du corps au dernier relevé est de **0,00 mm³** à la précision du rapport.

Au réveil, la levée atteint **12,13 mm** et la tête finit à **0,058 mm** du neutre simulé. La largeur totale en dodo est **155,00 mm**. En profondeur, les antennes portent l’encombrement à **201,16 mm** sur toute la phase passive et à **200,84 mm** au dernier relevé. Sur les 3 009 poses du cycle avec la gaine Ø9 mm réglée à **165,0 mm** jusqu’au centre de la bride, les jeux minimaux sont **3,67 mm** côté parois, **5,75 mm** côté liaisons et **3,53 mm** côté nappe. Le rayon minimal de la ligne centrale vaut **4,94 mm**. La souplesse du faisceau réel à ce rayon reste à vérifier. Le bord extérieur de la monture est chanfreiné, avec **0,00 mm³** d’intersection au repos. Sur les 125 positions des cinq premiers millimètres du réveil, le jeu minimal avec les éléments optiques est **0,30 mm**. [Rapport comparatif, rubrique `video_centree`](mesures-emboitement.json)

### Faisceau pendant les gestes de tête

Les MG90S reçoivent les mêmes consignes qu’avant le réglage de la bride. Le test réutilise leurs limites d’effort et leurs paramètres dynamiques sur les six gestes, l’extension et le cycle. Le précédent relevé des grands gestes avait utilisé les actionneurs par défaut du XML lors du rechargement de la scène. Les écarts précédemment annoncés de −0,73 mm et 2,08 mm concernaient cette autre dynamique.

| Mouvement | Amplitude atteinte | Gaine / parois | Gaine / liaisons | Gaine / nappe |
|---|---:|---:|---:|---:|
| Non | −24,36° à +23,71° | 3,91 mm | 3,92 mm | 3,53 mm |
| Curiosité | −17,63° à +17,68° | 3,75 mm | 5,91 mm | 3,53 mm |
| Hochement | −17,29° à +14,20° | 3,91 mm | 5,94 mm | 3,53 mm |
| Extension motorisée | 1 812 poses | 3,90 mm | 3,98 mm | 3,53 mm |

Chaque paire de gestes compte 516 poses. Le contrôle comprend aussi 3 009 poses du cycle et la pose manuelle de réglage, soit 6 370 poses en tout. [Réglage de la gaine](bride-reglage.md)

### Peut-on replier les antennes entières dans le pied ?

Avec la tête centrée dans sa pose de dodo, chaque pivot actuel a été balayé sur toute sa course, par pas de 0,1° au maximum. Le calcul inclut les extrémités, tient compte d’une hauteur maximale de 240 mm et majore le déplacement des sommets entre deux angles testés. Sur la fixation droite, **au moins 45,69 mm dépassent** du carré de 155 mm. Pour rester dans le carré avec ces axes, la hauteur devrait être d’au moins **322,03 mm**, avant même de vérifier les contacts et la tenue passive. La profondeur du cycle livré atteint **201,16 mm**. [Calcul reproductible sur les maillages](etudier_repli.py)

Un essai avec les deux axes déplacés en miroir a donné 155,00 × 154,995 mm à l’arrêt. Sur la trajectoire, les deux tiges rencontrent le haut du corps et l’arrière de la tête. Une autre implantation donnait environ 188,33 mm de profondeur à l’arrêt, avec un jeu positif sur 124 poses échantillonnées entre les tiges et les coques. Cette seconde étude demande encore des logements de MG90S et une vérification des fixations et du mouvement complet. La configuration retenue garde les petites pastilles contre les joues et les tiges entières.

## Résultats des deux poses DIY antérieures

| Mesure simulée | Dodo compact | Pose inspirée du clip |
|---|---:|---:|
| Grand / petit verre visibles de face après 120 s | 51,8 % / 61,4 % | 0 % / 7,9 % |
| Enveloppe mesurée depuis la coupure, profondeur × largeur × hauteur | 155,00 × 154,995 × 229,15 mm | 199,38 × 159,32 × 227,76 mm |
| Relevés sur quatre zones portantes de la coque, moteurs coupés | 120 sur 120 | 120 sur 120 |
| Erreur finale de position au réveil | 0,178 mm | 0,058 mm |
| Jeu minimal calculé entre faisceau et parois sur le cycle | ≥ 3,42 mm | Critère de 3 mm en échec |
| Intersection des maillages visibles tête/corps en fin de repos | 224 mm³ | 103 mm³ |

Les quatre zones sont des contacts calculés sur la coque. La simulation emploie les volumes de collision simplifiés de Pollen. Le recoupement des STL visibles empêche de conclure à un réveil sans frottement sur pièces imprimées. Les mesures de visibilité divisent le nombre de pixels visibles de chaque verre par la surface projetée du même verre isolé dans la même pose. [Mesures des deux poses](mesures-emboitement.json)

### Dodo compact et réveil

Les pointes des antennes dépassaient de 23,27 et 20,99 mm vers l’arrière sur la première version. Le logement de la tige pivote de 6° dans chaque pastille. Les tiges sont entières et les deux antennes se replient successivement pour éviter leur collision. Sur les joues, un raccord progressif de 1,15 mm au maximum permet de centrer la tête dans le pied. La tête finit sa descente avant la coupure. Le contrôle de l’empreinte porte sur l’instant de coupure et 120 poses espacées d’une seconde. Les cotes sont numériques et le pied nominal possède à lui seul une dimension de 155 mm.

La tête remonte d’abord de 12,14 mm. Sur les cinq premiers millimètres, la dérive horizontale atteint 0,37 mm. Le contrôleur ramène ensuite la tête au neutre avec 0,25° d’écart. Cette précision est obtenue avec les angles réels lus dans le simulateur. Les prises trois fils des MG90S ne fournissent pas cette mesure à la Servo 2040.

La reprise basse du faisceau Ø9 mm a changé. La longueur libre jusqu’à la bride atteint **185,3 mm**, mesurée sur la gaine. Sur 5 543 poses de cycle, d’extension et de gestes, le faisceau conserve au moins **3,42 mm** côté coque, **3,53 mm** côté nappe et **3,65 mm** côté articulations. Le rayon minimal de la ligne centrale vaut **6,39 mm**. La tenue de ce rayon et de la reprise basse doit être vérifiée avec le câble réel. Le haut-parleur de 5 W a été déplacé. Son gabarit laisse **6,45 mm** avec la biellette nº 3. Le Pi 4 garde **3,90 mm** avec les moyeux et le Henge **3,53 mm** avec les palonniers. [Réglage de la bride](bride-reglage.md) · [Rapport des mouvements](mesures-repli-mg90s.json)

### Pose inspirée du clip

Le tangage de tête atteint **20,0°** au repos. À l’instant de coupure, il reste 5,3 % du grand verre et 4,3 % du petit visibles de face. Après deux minutes, la tête dépasse du pied de **4,32 mm sur le côté**, même en faisant abstraction des antennes. Une des tiges dépasse de **44,38 mm à l’arrière**. Le jeu du faisceau avec la coque supérieure a une borne inférieure de **−4,51 mm** sur le cycle. La variante demande une nouvelle implantation avant impression. Les trous de fixation et la hauteur du bord avant sont ceux de la coque de référence.

## Amplitudes obtenues en mouvement

![Dodo compact, neutre, curiosité et hochement, même caméra](repli-expressions.png)

| Mouvement | Angle réellement atteint dans chaque sens |
|---|---:|
| Hochement « oui » | −17,3° à +14,2° |
| Tête penchée, curiosité | −17,6° à +17,7° |
| Rotation « non » | −24,4° à +23,7°, dont −14,6° à +13,9° pour le cou seul |

Ces six gestes partent du neutre et y reviennent. Ils conservent leurs amplitudes pendant l’essai du faisceau. Les masses et les frottements des pièces imprimées restent à mesurer.

## Reproduire les essais

Depuis la racine du dépôt, dans l’environnement de simulation du projet :

```text
python pollen-diy/essai_repli.py --rapport pollen-diy/mesures-repli-mg90s.json
python pollen-diy/essai_emboitement.py --rapport pollen-diy/mesures-emboitement.json
```

Le premier programme valide les critères de mouvement et d’encombrement de la pose compacte. Le second compare le masquage des yeux et l’intersection des coques dans les deux poses. La mesure optique nécessite le rendu hors écran de MuJoCo.
