# Les antennes et le moyeu de Pollen

Les deux tiges se logent directement dans la partie tournante. Le même STL de Pollen sert deux fois, dans des montages en miroir. Le STL en millimètres conserve les 4 834 triangles de la source, son diamètre de 22 mm et le logement de la tige. Le maillage ne décrit pas le pas de vis. Vérifier la rétention, l’embout et la prise des vis sur les composants physiques avant de commander les servos en charge. [Moyeu à imprimer deux fois](../corps-interieur/moyeu-antenne-pollen-mm.stl) · [Moyeu source](https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/descriptions/reachy_mini/mjcf/assets/antenna_body_3dprint.stl)

Les pivots de Pollen sont espacés de 104,39 mm. Dans le repère de la tête, leurs directions valent (0,8613 ; ±0,4973 ; −0,1045). Les deux tiges de 165,38 mm peuvent ainsi dessiner un X en vue de face. Dans la pose de test −30° / +30°, les maillages s’interpénètrent. En commandant −31° / +35°, l’écart entre les surfaces passe à 3,17 mm. Ces angles décrivent l’essai sur les fichiers constructeur. Les commandes de la photographie sont inconnues. [Articulations et repères du modèle Pollen](https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/descriptions/reachy_mini/mjcf/reachy_mini.xml#L495-L521)

Avec nos MG90S, un adaptateur propre à chaque côté relie le palonnier au dos du moyeu. Son décalage transversal est de 12,52 mm dans le plan du palonnier et reste visible de profil. La tige entre dans le logement natif du moyeu. Les deux butées de parking se trouvent à l’intérieur de la coque. Pour le geste « Timidité », la gauche prend un peu d’avance. Dans la pose croisée à +20° / −10° les maillages gardent 4,82 mm entre les tiges.

![Pollen, ancien montage DIY et montage DIY avec le moyeu de Pollen](antennes-pollen-diy.png)

Pour reproduire les deux mesures sur le modèle de référence, placer le dépôt Pollen à la révision 77e6fbc sur le disque, puis lancer depuis la racine du projet.

```sh
python simulation/mesurer_antennes_pollen.py /chemin/vers/reachy_mini
python corps-interieur/verifier_butees_interieures.py
```
