# Six biellettes Pollen sur MG90S avec le Henge dans le pied

> **[Biellettes Pollen sur MG90S — montage non fonctionnel](../../BIELLETTES-POLLEN-NON-FONCTIONNEL.md).** Les pièces spécifiques sont réservées à l’étude. Ne pas les commander ni les imprimer pour assembler le robot.

La simulation associe six exemplaires du [bras commun de 40 mm](bras-commun-pollen-40mm.stl), six biellettes Pollen de 85 mm et la jupe de l’empilage. Les cotes ci-dessous documentent cet essai.

La nouvelle portée de rotule recule de 1,25 mm sur une rampe de 11 mm. Chaque coupe transversale du bras conserve sa section de matière. Le raccord du moyeu reste à 3,2 mm. Deux languettes intérieures de la jupe sont raccourcies de 3 mm à leur extrémité libre. La plus proche des trois fixations électroniques est à 11,49 mm de la matière retirée.

## Visserie au pied des biellettes

| Branches | Cale métallique entre le bras et la bille | Vis fraisée M3, longueur tête comprise |
| --- | --- | --- |
| S1 et S6 | 1,5 mm | 16 mm |
| S2, S3, S4 et S5 | 2,5 mm | 17 mm |

Les six cales ont un diamètre intérieur de 3,2 mm et un diamètre extérieur de 5 mm. Le modèle utilise une tête fraisée Ø6 mm, le palonnier double court du MG90S (perçages à ±5,5 mm) et un écrou M3 de 2,4 mm logé sous le bras. Pour utiliser des vis de 18 mm, raccourcir et ébavurer l’extrémité filetée. La longueur inclut la tête. Vérifier la prise de tout l’écrou et la liberté de l’œil autour de la bille après serrage.

## Jeux mesurés en simulation

| Jeu minimal bras imprimé–œil mobile | Descente | Repos | Réveil | Émotions de l’Atelier, « oui » compris |
| --- | ---: | ---: | ---: | ---: |
| Six branches | 3,151 mm (S1) | 3,419 mm (S1) | 3,314 mm (S3) | 3,330 mm (S3) |
| S4 | 3,505 mm | 3,505 mm | 3,525 mm | ≥ 4,07 mm |

Les 5 450 poses couvrent la descente, le repos, le réveil, les six trajectoires de tête et 1 527 poses distinctes du lecteur d’expressions de l’Atelier. Les commandes gardent leur amplitude. En dodo, les quatre zones portent la tête aux 120 relevés espacés d’une seconde, servos sans couple. Au réveil, l’écart au neutre atteint 0,061 mm et 0,111°. Les obstacles électroniques contrôlés, dont le haut-parleur et le fil du DHT22, gardent au moins 3 mm avec les pièces mobiles testées. Les rapports donnent les paires et poses contrôlées.

**Premier montage à blanc.** Sur S3, le jeu entre l’œil mobile et sa propre vis descend à **0,640 mm** au réveil, et celui avec sa cale à environ 1,4 mm. Les biellettes voisines passent à environ 1,97 mm entre elles. Le bras passe à 1,80 mm du carter de son propre servo. Vérifier ces passages à la main, servos hors tension, en particulier avec les têtes de vis et les palonniers du lot réel. La flexion en charge et les tolérances de l’impression restent à mesurer.

Sur Kobra S1 en PLA, buse de 0,4 mm et couches de 0,20 mm, le bras retourné de 180° autour de X utilise environ 2,33 g avec supports classiques. La jupe dans son orientation STL utilise environ 115,23 g.

[Rapport numérique et empreintes des deux STL](verification.json) · [Autres pièces de l’empilage](../../communes/empilage/)
