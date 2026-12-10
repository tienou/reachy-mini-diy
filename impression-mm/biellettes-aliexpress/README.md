# Chapes AliExpress K sur coque Pollen

**Pour tester votre lot, imprimez un seul bras et le témoin S3/S4 du [prototype AliExpress corrigé](prototype-chapes-K/).** Il utilise des attaches hautes espacées de 17,3 mm et un bras commun aux six MG90S. Les grandes pièces attendent la vérification de la vis contre le plastique de la chape réelle. Les [résultats des trois premiers bras](analyse-empilage-et-emotions.md) documentent les versions précédentes.

**Bêta 34** · [Empilage commun et cycle vérifié](../communes/empilage/). Les cinq contacts mesurés avec le bras Pollen imposent un [essai sur une branche](essai-2mm/) avant impression en série. Les valeurs du cycle de la bêta 29 ci-dessous documentent l’ancienne implantation.

Le dessin du vendeur pour la variante **K 3mm L15mm M3** donne un alésage de bille de **3 mm**, une **longueur totale de 15 mm** et un filetage femelle **M3**. La largeur de la bille entre les faces d’appui, la largeur et l’épaisseur de l’œil, l’angle de débattement et la profondeur utilisable du filetage restent à mesurer. [Fiche vendeur](https://fr.aliexpress.com/item/1005009843752666.html) · [Dessin coté de la variante K](https://ae-pic-a1.aliexpress-media.com/kf/S6290975ae9f1405bad2a6f43db8b92f2u.jpg)

1. Imprimer le gabarit à 100 %. Ses deux trous de Ø3,2 mm sont espacés de **85 mm entre axes**, comme le modèle numérique Pollen. Utiliser deux piges lisses de Ø3 mm et vérifier l’entraxe imprimé.
2. Présenter deux chapes avec leurs billes au-dessus des piges. Mesurer sur le lot réel la distance **d** entre le centre de la bille et l’entrée du filetage, puis choisir un engagement **e** compatible avec la profondeur utilisable. Pour deux chapes identiques, la longueur de tige vaut **85 − 2d + 2e**, en mm. Vérifier l’engagement aux deux bouts avant de couper les six tiges.
3. Régler une biellette à la main. Le montage final demande aussi de vérifier la portée latérale de chaque bille, son inclinaison maximale et le passage de la visserie aux deux extrémités.

Le gabarit sert à régler l’entraxe. Il ne valide ni le dégagement des yeux ni le choix des entretoises sur le robot. La vis fraisée et les jeux de la branche nº 3 publiés pour Pollen concernent la bille de Pollen. Garder les chapes jusqu’à l’essai de montage.

### Débattement à vérifier sur la pièce reçue

Le cycle de référence exige au minimum **10,69° à la descente** et **12,83° au réveil** aux billes inférieures (maximum des six branches). Sur S3 seule, ces valeurs sont 10,37° et 8,75°. Il s’agit de l’inclinaison de la tige hors du plan perpendiculaire à la vis. La liberté réelle dépend aussi des deux yeux, des rondelles et de la visserie. [Résultats branche par branche](https://github.com/tienou/reachy-mini-diy/blob/v0.1.0-beta.28/pollen-diy/etudes/bras-s3/debattement-chapes.json)

### Cordon DHT22 commun aux deux montages

Avec six bielles à entraxe de 85 mm, le fil Ø2,4 mm garde au moins **3,368 mm en S4 à la descente et au repos** et **3,846 mm en S5 au réveil**. Le minimum avec les tiges M3 dépasse 10 mm. Le premier trajet de la bêta 29 donnait respectivement 0,60 et 2,58 mm.

Le calcul utilise douze cylindres à bouts plats de Ø10 × 15 mm, avec le centre de bille à 5 mm de l’extrémité. Il couvre 66 481 pas de descente et repos et 14 657 pas de réveil, avec les inerties et les articulations du modèle de référence. La tête reste posée, servos coupés, pendant les 120 relevés en dodo. L’écart final au neutre est de 0,058 mm et 0,11°. Mesurer les chapes livrées, leur visserie et leur débattement pour vérifier que le montage réel entre dans ces hypothèses. [Plan du fil](../passage-dht22/plan-dht22.svg) · [Détail des mesures](../passage-dht22/mesures.json)
