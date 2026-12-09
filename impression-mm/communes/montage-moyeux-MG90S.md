# Monter les deux antennes sur les MG90S

La même [interface à imprimer](antenna_interface_3dprint.stl) se monte des deux côtés, entre le palonnier double court livré avec le servo et la [pastille extérieure](pastille_antenne_repli.stl). La tige entière se visse dans la pastille. Les biellettes Pollen et AliExpress utilisent cette même tête.

## Premier essai avant les grandes impressions

1. Imprimer **une** interface en PLA à 100 %, retournée de **180° autour de X**. Sur le profil Kobra S1, compter **0,82 g** de PLA avec **0,03 g** de supports classiques et environ **4 min 8 s**. Imprimer une pastille pour vérifier l’emboîtement.
2. Présenter le palonnier sur la pièce. Les axes des deux trous sont espacés de **11 mm**, les ailes mesurent **1,7 mm** d’épaisseur et le palonnier court mesure environ **15,9 mm** de bout en bout. Le manchon modélisé fait **6,8 mm** de diamètre et dépasse de **2,8 mm** derrière les ailes. Les deux trous doivent laisser passer les vis M2. Si le palonnier livré diffère, relever ses cotes avant un montage en série.
3. Sur l’établi, fixer d’abord le palonnier sur les cannelures avec la vis d’origine du MG90S. Le logement de l’interface réserve une tête de vis de **4,4 mm de diamètre et 1,4 mm de haut**. Vérifier la position et la prise sur l’arbre. Le palonnier doit tourner librement devant le carter.
4. Insérer un écrou M2 dans le logement hexagonal central de l’interface, côté moteur, jusqu’au fond. Poser l’interface sur le palonnier puis introduire **deux vis fraisées M2 × 6** depuis la face pastille. Tenir deux écrous M2 de **4 mm sur plats et 1,6 mm d’épaisseur** derrière les ailes. Orienter un plat de chacun vers le manchon central pour le dégager. Serrer avant d’installer le servo dans la tête.
5. Poser la pastille dans son détrompeur. Utiliser une vis **M2 à tête cylindrique ou bombée, longueur utile 5,5 mm sous tête**, qui vient prendre l’écrou central. Une vis M2 × 6 raccourcie à 5,5 mm et ébavurée convient au gabarit. La tête modélisée fait Ø3,8 mm. Vérifier que la pastille porte sur l’interface avant que la vis arrive en butée.
6. Monter le servo et essayer la rotation à la main hors tension, sans forcer ses butées. Vérifier l’absence de frottement entre la pastille et la coque pendant le repli et le redressement. Dupliquer ensuite l’interface et la pastille pour la seconde antenne.

## Jeux nominaux sur toute la course

| Surfaces en regard | Gauche | Droite |
| --- | ---: | ---: |
| Interface imprimée ↔ carter du servo | ≥ 5,449 mm | ≥ 5,449 mm |
| Palonnier du commerce ↔ carter du servo | ≥ 0,949 mm | ≥ 0,949 mm |
| Visserie ↔ carter du servo | ≥ 1,399 mm | ≥ 1,399 mm |
| Interface imprimée ↔ coque arrière | ≥ 1,071 mm | ≥ 1,097 mm |
| Pastille extérieure ↔ coque arrière | ≥ 0,684 mm | ≥ 0,724 mm |

La vérification géométrique couvre les 180° de chaque pivot en miroir, avec la visserie et les supports de servo. L’ajustement des cannelures et le serrage dépendent des pièces reçues. Le cycle simulé avec les six biellettes de 85 mm conserve les quatre zones d’appui pendant 120 s sans couple. Au réveil, la tête revient à 0,063 mm et 0,113° du neutre.

Dans la version précédente, l’ancien palonnier du servo Pollen occupait **30,90 mm³** du gabarit MG90S de chaque côté, dont **17,26 mm³ dans le carter fixe**. Le modèle actuel utilise le palonnier double MG90S et les vis du montage ci-dessus. [Contrôle géométrique reproductible](https://github.com/tienou/reachy-mini-diy/blob/v0.1.0-beta.33/pollen-diy/verifier_moyeux_mg90s.py)
