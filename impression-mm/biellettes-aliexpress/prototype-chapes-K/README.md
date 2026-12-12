# Chapes AliExpress K sur la coque Pollen — essai unitaire

**Pour le montage raccourci de 9 mm avec les deux Pololu**, utiliser ensemble les [trois STL et le plan de câblage de la variante compacte](compact-9mm/README.md). Les cotes de pied et de jupe ci-dessous décrivent la bêta 45 qui sert de référence.

**Imprimez d’abord un seul bras et le témoin supérieur S3/S4.** Ils reproduisent les attaches du prototype à leur taille réelle. Le jeu entre chaque chape achetée et la tête de sa propre vis reste à vérifier sur la pièce. Le dossier `coque-prototype` contient les grandes pièces pour la suite de l’essai.

## Montage

Les porte-fusibles précâblés F1 et F2 sont modélisés à Ø10,30 × 47,24 mm, avec 7 mm de fil dans le prolongement de chaque extrémité. Dans le pied fixe, les corps sont distants de 3,70 mm. Le départ de fil le plus proche de la paroi conserve 3,35 mm.

Le [pied du montage K raccourci de 2 mm](coque-prototype/Pied-rehausse-19mm.stl) remplace le pied commun à l’impression. Le fond conserve 2 mm d’épaisseur. Dans cette variante, la connectique fixe du Henge conserve 1,05 mm sous elle, et le Henge lui-même 1,55 mm. Les hauteurs calculées passent à 464,05 mm au réveil et 272,36 mm en dodo. Vérifier la marge sous la fiche réelle avant de fermer le pied.

La simulation du montage collé donne 3,07 mm entre le haut-parleur et la chape supérieure S1 en dodo et 3,12 mm entre le fil du haut-parleur et le bras S1 pendant le « oui ». L'emplacement des soudures à l’intérieur du Ø45 et leur orientation restent à confirmer sur le haut-parleur câblé.

Pour le MakerMind 5 W à coller, imprimer une [jupe K à trois plots](coque-prototype/jupe-collage-K.stl) et une [bague de collage Ø45 mm](coque-prototype/bague-collage-45-K.stl), à plat et à 100 %. Utiliser la jupe K à la place de la jupe commune. Fixer la bague aux plots avec les trois vis M2 × 5. Passer les fils soudés et l’arrière du haut-parleur par l’ouverture, puis coller uniquement le rebord rigide Ø50 sur la portée. Laisser la membrane et sa suspension libres. Le haut-parleur dépasse de 3 mm et descend de 17 mm sous la portée. Les trois brides de serrage du montage antérieur sont inutiles pour cette variante.

Sur les 5 581 poses simulées du dodo, du réveil et des gestes, le jeu minimal avec les pièces mobiles atteint **3,40 mm pour la jupe**, **3,63 mm pour les cordons JR** et **3,23 mm pour le câble USB**. À la sortie de la Servo 2040, le montage admet **2,70 mm entre un cordon JR et la fiche fixe voisine**, pour un cordon plat modélisé à 2,00 mm d’épaisseur. Les mesures sur les cordons concernent les 32 premiers millimètres après les fiches. [Mesures de la jupe et des cordons](controle-jupe-cordons-125.json)

Le principe de Varshil est de fixer une bille creuse au bras du servo, de monter une chape à chaque bout d’une tige filetée M3, puis de régler les six tiges à la même longueur entre centres. Ici, l’entraxe des biellettes est de **85 mm** et celui du bras est de **40 mm**. Le même bras se monte sur les six MG90S. Les douze chapes sont du type **K 3 mm L15 mm M3**. [Guide d’assemblage de Varshil, étapes 2.3, 2.4 et 4.1](https://github.com/vjg28/diy-reachy-mini/blob/e7bf22fddf20b0f9c679d15e6afb067a741e6447/4-assembly/ASSEMBLY.md)

| Pièce du prototype | Modification |
|---|---|
| Bras MG90S | Le bout du bras recule de 3,2 mm supplémentaires par rapport à l’essai « 2 mm ». Les six pivots bas gardent leur centre. La portée autour de l’axe du servo reçoit un dégagement arrondi. |
| Cou avec selle de faisceau | Les deux attaches de chaque paire s’écartent de 1,65 mm chacune. L’entraxe de la paire passe de 14 à 17,3 mm. Les axes des vis sont inclinés par paires. Les six logements M3 ont une portée plane et une empreinte hexagonale pour retenir l’écrou. |
| Avant de la tête | Deux dégagements sous la face avant libèrent les chapes. |
| Jupe | Les évidements suivent le débattement des six bras. La jupe et ses supports restent d’un seul tenant. |
| Faisceau du cou | La reprise basse est cotée depuis le corps rehaussé. Réserver 167 mm le long du faisceau Ø9 entre le repère bas et la bride. Les points de reprise et la direction de la boucle figurent dans les mesures. |

## Essai avant de couper les six tiges

1. Imprimer **une fois** le bras et le témoin S3/S4, à 100 %. Utiliser le gabarit d’entraxe de 85 mm déjà fourni. Le témoin est une découpe du vrai cou. Il reçoit deux chapes avec les orientations de vis du prototype.
2. Mesurer la largeur **B** de la bille métallique entre ses deux faces, son dépassement de chaque côté de l’œil, l’épaisseur de l’œil et la profondeur de filetage. Le volume de réserve utilisé pour chaque chape fait Ø10 × 15 mm. Le centre de la bille est supposé à 5 mm de l’extrémité arrondie.
3. Reproduire la fixation sur le témoin. La cote entre la portée et le centre de la bille vaut **12,8 mm en haut** et **10,2 mm en bas**. La longueur de l’entretoise métallique entre la portée et la bille vaut cette cote moins **B/2**. Pour une bille de 6 mm, cela donne **9,8 mm en haut** et **7,2 mm en bas**. Le calcul de visserie utilise un tube Ø4,3 extérieur, une cale extérieure de 0,4 mm, une tête de vis Ø5,7 × 1,7 mm et un écrou M3 de 2,4 mm. Ces valeurs sont des hypothèses à comparer au lot reçu. La vis doit serrer la bille tout en laissant tourner l’œil.
4. Mettre deux chapes en place sur le témoin. Avec une tige provisoire, vérifier **au moins 24° d’inclinaison en haut et 15° en bas** par rapport au plan perpendiculaire à la vis, dans les deux sens et au serrage prévu. Vérifier le jeu près de la tête de vis avec une cale d’épaisseur, ainsi que l’absence de point dur ou de desserrage de la chape sur la tige. À 50 mm du centre de la bille, 24° correspondent à un déplacement axial de 20,3 mm, et 15° à 12,9 mm.
5. Pour une biellette montée aux deux extrémités, régler l’orientation relative des chapes en présentant les deux articulations sur leurs axes. Vérifier ensuite un cycle lent sur le prototype. La longueur de tige à couper est **85 − 2d + 2e**, où **d** est la distance entre le centre de bille et l’entrée du filetage et **e** l’engagement choisi dans chaque chape.

Le cylindre utilisé pour la chape englobe aussi la bille et son alésage. Il recoupe la tête de sa propre vis dans la simulation. Les cotes du vendeur ne permettent pas de départager une interférence réelle avec le plastique et le volume vide autour de la bille. Raccourcir une vis côté écrou conserve la position de sa tête.

### Résultats de référence avant le raccourcissement de la jupe

| Contrôle | Minimum relevé avec marge numérique |
|---|---:|
| Chapes supérieures S3/S4 au réveil | 3,67 mm |
| Œil inférieur S4 et bras, tête posée | 3,03 mm |
| Têtes de vis inférieures S2/S3 | 3,36 mm |
| Écrous supérieurs S3/S4 | 5,23 mm |
| Chape et haut-parleur | 3,03 mm |
| Bielle et fil DHT22 | 7,01 mm |
| Faisceau Ø9 et paroi du cou | 3,92 mm |

La simulation couvre 5 581 poses, dont 1 527 poses distinctes des 20 émotions et du « oui ». Les quatre zones du corps portent la tête à chacun des 120 relevés en dodo, couple coupé. Au réveil, l’écart au neutre est de 0,071 mm et 0,119°. Les points de contact calculés au repos se trouvent à plus de 31 mm de la retouche de la face avant.

Le calcul emploie les inerties et frottements du modèle de référence. Les commandes des expressions gardent leurs amplitudes d’origine. Le recalage du zéro mécanique des six bras figure dans le champ `calage` du relevé. À partir de la bêta 37, le choix **AliExpress K · M3** dans l’Atelier affiche cette géométrie avec le cycle et les émotions mesurés. Le rayon minimal de la ligne centrale du faisceau Ø9 atteint 6,02 mm avec le réglage de 167 mm. Vérifier ce coude avec les câbles réels. La résistance du PLA, les tolérances des pièces imprimées et le débattement du lot de chapes demandent aussi un essai réel.

[Mesures du prototype](mesures.json) · [Étude des premiers bras](../analyse-empilage-et-emotions.md)

### Supports des antennes

Pour JR15 et JR17, imprimer [le support gauche](coque-prototype/support-antenne-gauche.stl) et [le support droit](coque-prototype/support-antenne-droit.stl) à la place des deux supports communs. Poser les fils dans les passages ouverts avant de visser les moteurs. [Cotes et contrôle des mouvements](../../../pollen-diy/etudes/cablage-atelier-k/supports-antennes-ouverts/README.md).
