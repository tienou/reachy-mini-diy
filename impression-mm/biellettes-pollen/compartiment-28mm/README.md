# Six biellettes Pollen sur MG90S · compartiment de 28 mm

> **[Biellettes Pollen sur MG90S — montage non fonctionnel](../../BIELLETTES-POLLEN-NON-FONCTIONNEL.md).** Les pièces spécifiques sont réservées à l’étude. Ne pas les commander ni les imprimer pour assembler le robot.

Pour le montage avec le Henge dans le pied de 21 mm, voir l’étude du [bras dans le dossier empilage](../empilage/).

Utiliser six biellettes Reachy Mini de **85 mm de bille à bille**, avec les six adaptateurs de **40 mm d’entraxe**. Cette implantation garde le pied de 155 × 155 mm, la Servo 2040 centrale inclinée de 3° et le haut-parleur MakerMind 5 W à sa position relative dans le corps. Le Pi 4 et le Henge se logent ensemble sous le mécanisme. Les cotes sont nominales. Faire un montage à blanc avant de fixer le faisceau et les cartes.

## Pièces de cette variante

**L’étude à six bras identiques utilise six exemplaires du [bras commun S1 à S6](bras-commun-S1-S6-40mm.stl).** Chaque branche reçoit un palonnier double court et un écrou M3 ordinaire. Monter une vis fraisée M3 × 14 sur S1, S2, S4, S5 et S6. Sur S3, utiliser une vis fraisée M3 × 18 et une entretoise métallique de 2,5 mm (Ø intérieur 3,2 mm, Ø extérieur 5 mm). [Cotes, montage et mesures du cycle](variante-S1-pollen/).

Imprimer à 100 % en millimètres. Les deux pièces qui portent le nom de « corps inférieur » et de « couronne supérieure » forment ensemble le nouveau compartiment. La tablette annulaire et le couvercle ajouré sont intégrés aux demi-coques. Orienter le plan de séparation à plat et vérifier l’emboîtement à sec. Le centrage présente un recouvrement de 2 mm et un jeu radial nominal de 0,25 mm. Ce joint de centrage ne constitue pas un verrouillage. Utiliser la coque haute à poche intérieure de ce dossier au-dessus de la couronne. La tête et le pied proviennent des pièces communes.

## Montage précédent à bras spécifiques (bêta 30)

Les six fichiers numérotés à la racine correspondent à cette version. Le [premier essai de bras S1 droit](variante-S1-droit/) dispose également de son propre guide.

| Emplacement | Adaptateur | Quincaillerie modélisée côté bille |
|---|---|---|
| S1 | S1 reprofilé | Vis fraisée M3 de 14,5 mm tête comprise, écrou de 2,4 mm |
| S2, S5, S6 | Un exemplaire par emplacement | Vis fraisée M3 de 16 mm tête comprise, écrou frein de 4 mm |
| S3 | S3 | Vis fraisée M3 × 18, écrou frein logé |
| S4 | S4 déporté | Vis fraisée M3 de 13,5 mm tête comprise, écrou bas de 1,8 mm |

Le calcul utilise un palonnier double de 1,7 mm d’épaisseur. Vérifier les trous à ±5,5 mm sur S1, S2, S4, S5 et S6 et à ±9 mm sur S3. Monter les bras au bon emplacement. La position des cartes et les départs de fiches font partie du résultat. Le [trajet du DHT22](fil-propose.json) utilise une enveloppe de Ø2,4 mm.

## Contrôle du cycle de la bêta 30 à bras spécifiques

| Borne inférieure du jeu, en mm | Descente | Dodo | Réveil |
|---|---:|---:|---:|
| Henge et biellette nº 5 | 3,013 | 3,013 | 3,027 |
| Pi 4 équipé et biellette nº 2 | 3,262 | 3,262 | 3,270 |
| MakerMind et branche la plus proche | 4,484 | 4,516 | 4,565 |
| Fil DHT22 et coque | 3,387 | 3,387 | 3,387 |

Le minimum global des équipements déplacés atteint **3,005 mm** entre la connectique du Henge et la tablette. À +27,9 mm, la borne garantie entre le Pi 4 et le porte-fusible descend à 2,970 mm. +28 mm est la plus petite hauteur vérifiée parmi les placements explorés. Le modèle replié mesure **253,61 mm de haut et 200,69 mm de profondeur** avec les antennes entières. La tête garde quatre zones d’appui pendant 120 secondes sans couple. Au réveil elle revient à 0,058 mm et 0,111° du neutre.

Cette bêta fournit les coques et les adaptateurs pour ajustage. Les essais couvrent les fiches et les départs de fils, ainsi que tout le trajet du DHT22. La tenue des fixations des cartes, le passage des longueurs libres des autres cordons et les tolérances de montage restent à qualifier sur les pièces physiques. Cinq microns de marge sur le seuil des 3 mm ne constituent pas une tolérance d’impression.

[Cycle et jeux des équipements](mecanique.json) · [Six branches équipées](lot-equipe.json) · [Mesures du fil](jeux-fil.json) · [Positions du Pi et du Henge](choix.json)
