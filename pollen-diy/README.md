# Reachy sur la mécanique de Pollen

> **[Biellettes Pollen sur MG90S — montage non fonctionnel](../impression-mm/BIELLETTES-POLLEN-NON-FONCTIONNEL.md).** Les pièces spécifiques sont réservées à l’étude. Ne pas les commander ni les imprimer pour assembler le robot.

**Derniers essais MG90S.** Antennes entières repliées, retour au neutre et amplitudes réellement atteintes sur les trois axes de la tête. [Voir les poses et les mesures](repli-dodo.md).

**Prototype numérique du 5 décembre 2026. La recette de montage échoue avec les neuf MG90S.** La bêta Windows 0.1.0-beta.10 propose le cycle du prototype Pollen sous **Modèle 3D → Dodo Pollen · prototype**. Les STL de ce dossier servent à étudier les pièces et à vérifier leur encombrement avant impression.

**Révision du 6 décembre 2026.** Sur 1 341 poses MG90S, la nouvelle implantation laisse 3,90 mm entre le Pi 4 et les moyeux, 3,92 mm entre le haut-parleur et la biellette nº 3 et 3,53 mm entre le Henge câblé et les palonniers. [Vue 3D, STL et essais de la platine](platine-montage.md).

**Faisceau Ø9 mm avec ou sans NFC.** Une bride ouvrante à deux vis retient la gaine dans le passage oblique. La liaison Grove rejoint le faisceau mobile et le coaxial reste dans la tête. [Pièces à imprimer, réglage tête haute et essai MG90S](bride-reglage.md).

![Dodo et coupe de la maquette avec le modèle MG90S](implantation-dodo.png)

## Ce qui a changé

Le corps, la tête, les moyeux, les positions des axes et les six attaches sous la tête viennent du modèle original de Pollen. La tête porte directement sur le chant du corps en position basse dans la simulation de référence. Les quatre zones indiquées par le calcul correspondent à des surfaces de contact du modèle, sur une même coque. Le dessous de la tête reste libre pour la plateforme mobile.

Les neuf MG90S sont placés sur les axes Pollen. Les boîtiers du Pi 4, de la Servo 2040 et du Henge, leur connectique, le roulement 6012 et un haut-parleur 5 W de Ø50 × 24 mm occupent des volumes distincts dans l’assemblage. Il manque encore l’adaptation complète des supports bas, des palonniers et des interfaces entre les arbres et les moyeux. Les pièces Pollen existantes pour servos restent visibles à ces endroits pour déceler les conflits. Le modèle dynamique utilise toujours les inerties de référence. La caméra OV4689 occupe l’œil. Les deux cartes de la Flex et leur guide de nappe suivent la tête ensemble.

L’entraxe des six biellettes Pollen est de **85,00 mm entre centres de rotules**. Pour obtenir la coupe de tige M3, il faut retrancher les longueurs jusqu’aux centres des deux embouts montés et ajouter les profondeurs de vissage. Garder la tige de 1 m entière jusqu’au choix des embouts et du calage des servos.

## Résultats du dodo et du réveil avant déplacement de la platine

| Mesure | Actionneurs de référence Pollen | Hypothèse MG90S |
|---|---:|---:|
| Profondeur × largeur × hauteur au repos, en mm | 185,86 × 160,35 × 227,64 | 178,27 × 155,00 × 229,10 |
| Nombre minimal de zones chargées au cours des 120 s sans couple, relevé chaque seconde | 4 sur 4 | 0 sur 4 |
| Dérive horizontale sur les 5 premiers mm de levée | 6,88 mm | 1,80 mm |
| Écart entre position initiale et retour au neutre | 0,05 mm | 15,19 mm |
| Cou mobile dans le volume du Henge câblé, au repos | 5,00 cm³ | 5,52 cm³ |

La limite d’effort de l’essai MG90S est de 0,184 N·m par servo, avec les paramètres de l’adaptation précédente. Le résultat dépend du poids, du jeu, du frottement et de la raideur réels. Quand aucun contact n’atteint le seuil de mesure de 0,02 N, la portance directe par la coque est indémontrée à cet instant. Des essais avec correction des angles ont permis de charger les quatre zones pendant les 120 s mais la meilleure de ces trajectoires conservait un écart de plus de 19 mm au réveil. Un essai distinct de levée verticale en cinématique inverse atteint **12,09 mm** pour 12 mm demandés, avec seulement **0,37 mm de dérive** sur les 5 premiers millimètres. Ces essais utilisent un retour de position simulé. Le MG90S standard ne renvoie pas sa position au Pi.

La pointe des antennes dépasse vers l’arrière. Un balayage des seuls angles, par pas de 1° dans la pose de dodo MG90S mesurée, ne donne aucune position satisfaisant à la fois 155 × 155 mm et 240 mm de haut avec les axes Pollen actuels. Il faudra changer l’orientation des axes ou la pose de la tête sur le chant. L’empreinte du pied lui-même reste de 155 mm.

## Faisceau et nappe de la première implantation

La nappe de la reSpeaker, son guide et les deux connecteurs sont dans la tête. Les quatre conduits acoustiques ont chacun une longueur nominale de **15,075 mm** et un diamètre de 2,5 mm. Le calcul trouve **9,60 mm** de jeu entre la nappe et la caméra, **3,05 mm** et **3,06 mm** avec les boîtiers MG90S gauche et droit. Le jeu minimal avec la pièce arrière incluant le guide est de 0,15 mm, sans intersection de matière sur les maillages. Le rayon du guide nominal est de 12 mm. La réponse acoustique et l’assemblage de la nappe restent à essayer sur pièces.

Le câble qui relie le corps à la tête bouge à chaque geste. Sur les 1 047 poses contrôlées par configuration, les guides actuels exigent jusqu’à **153,58 mm** avant même de laisser de la réserve pour les virages. Une boucle de 180 mm donne au moins **3,67 mm** aux tiges modélisées par des cylindres Ø3. Son rayon de courbure descend toutefois à **2,85 mm** pour un faisceau estimé à Ø9. Ce trajet n’est pas approuvé. Les rotules, les clips, la sortie exacte du connecteur et la coque doivent aussi laisser la boucle s’ouvrir.

Plusieurs biellettes traversent le gabarit de la Servo 2040 et des prises du Pi entrent également dans la course du mécanisme. La platine Pollen d’origine empiète sur le Pi. Le Henge incliné de 45° près du centre dégage le cou mais empiète sur le haut-parleur et la Servo 2040. Une recherche grossière, avec les platines intérieures libres d’être redessinées, a trouvé des places individuelles pour le Pi, le Henge, la Servo 2040 et le haut-parleur. Les placements combinés échantillonnés ne logent pas les quatre à la fois. La grille de 3 mm et les gabarits conservateurs des fiches ne permettent pas d’en déduire une impossibilité mécanique. Pour réduire ces gabarits utilement, il faut les dimensions du haut-parleur effectivement utilisé, la saillie et la direction des neuf fiches servo et des USB branchés, et le rayon de courbure du câble souple retenu. La trajectoire du réveil devra ensuite être recalculée avec ces volumes et la nouvelle répartition de masse.

## Capteurs facultatifs

| Option | Montage prévu |
|---|---|
| DHT22 déjà disponible | Poche sur le flanc arrière, avec couvercle et trois fentes tournées vers l’air extérieur. L’écart de température après chauffe du Pi reste à mesurer. |
| LD2450 | Derrière la face avant du corps, avec glissières intérieures, réserve latérale de prise et peau en plastique devant le radar. |
| LTR-303 | Montage intérieur pour le module au format Adafruit, avec perçage Ø2,8 mm dans l’axe du composant photosensible. |
| GY-521 / MPU-6050 | Glissières solidaires de l’arrière de la tête pour mesurer son accélération et sa rotation. |
| NFC | Cassette sous le capot pour l’antenne déportée du Seeed Grove PN532 113020006, carte de commande dans la tête. |

La cassette NFC laisse **3,43 mm** jusqu’à l’anneau des micros et l’antenne en laisse **6,54 mm**. Le chemin de coaxial de 75,5 mm laisse 3,64 mm jusqu’à l’anneau et 11,10 mm jusqu’à la nappe. Il passe à 1,82 mm de la caméra et à 0,55 mm de la pièce du toit. Ces valeurs concernent une représentation de Ø2 mm. La longueur utile du coaxial, la prise et la portée à travers le toit restent à mesurer. Les 20 cm fournis par Seeed désignent la liaison Grove côté ordinateur. Le lecteur utilise l’UART avec adaptation correcte des niveaux au Pi. Le pilote USB officiel de Pollen vise le CLRC663.

| Achat éventuel | Articles | Port vers la France | Total constaté ou estimé |
|---|---:|---:|---:|
| Grove PN532 chez [Kiwi](https://www.kiwi-electronics.com/en/grove-nfc-2379), expédition UE | 17,99 € | dès 7,19 € | dès **25,18 €** |
| Même Grove chez [GoTronic](https://www.gotronic.fr/art-module-grove-nfc-13-56-mhz-113020006-21838.htm), France | 23,90 € | dès 4,50 € en relais | dès **28,40 €** |
| [PN532 monobloc sur Amazon](https://www.amazon.fr/dp/B0GYZXDR9J), autre support à dessiner | 7,99 € | inclus avec Prime lors du relevé | **7,99 €** |
| [Kit officiel Pollen](https://store.pollen-robotics.com/products/reachy-mini-accessory-pack), lecteur USB et trois chapeaux | 30,00 € | non confirmé | à déterminer |

Ces relevés du 5 décembre 2026 concernent la France métropolitaine. Pour le Grove, les deux offres retenues sont expédiées depuis l’UE. Les accessoires de lecture sont facultatifs. Le prototype ne comprend pas de logiciel de reconnaissance des chapeaux. [Notice du lecteur Seeed](https://wiki.seeedstudio.com/Grove_NFC/) · [Chapeaux NFC de Pollen](https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/docs/source/accessories/nfc_hats.md)

## Ouvrir et reproduire

Les mesures ci-dessus ont été effectuées sous Windows avec MuJoCo 3.4.0, NumPy 2.5.5, SciPy 1.18.1 et manifold3d 3.5.5. Exécuter depuis la racine du dépôt.

```text
python -m mujoco.viewer --mjcf=pollen-diy/scene.xml
python -m mujoco.viewer --mjcf=pollen-diy/scene-options.xml
python pollen-diy/options.py
python pollen-diy/options.py ld2450 dht22 ltr303 gy521 nfc
python pollen-diy/recette.py --rapport pollen-diy/mesures-base.json
python pollen-diy/recette.py --options --rapport pollen-diy/mesures-options.json
```

Les deux XML et leurs STL sont fournis. Pour créer une variante, préciser seulement les options voulues à `options.py`. Les fichiers sont exportés en millimètres dans le repère d’assemblage. Les pièces de coque, le couvercle du DHT22 et la cassette sont des pièces mécaniques. Les STL nommés d’après un circuit, une prise ou un câble représentent le volume occupé par le composant. Pour régénérer la référence depuis les fichiers Pollen d’origine, passer le dossier `src/reachy_mini/descriptions/reachy_mini/mjcf` de la révision indiquée à `pollen-diy/construire.py`.

La recette enregistre les mesures même lorsqu’elle termine en échec (code 1). Elle inclut le neutre, un petit hochement, la descente, le repos passif et le réveil. Les collisions des gabarits d’électronique sont mesurées sur les STL par intersections, séparément de la dynamique MuJoCo. La dynamique utilise les contacts de coque de Pollen, elle ne simule pas les efforts exercés sur une carte que le cou traverse. Les jeux des solides mobiles sont contrôlés sur 69 poses par scénario. Les mouvements extrêmes, les émotions, la tenue thermique, la directivité des micros et la portée radio restent à qualifier sur cette nouvelle mécanique. Les neuf régressions de la version Varshil ont été rejouées avec succès.

[Mesures sans options](mesures-base.json) · [Mesures avec les cinq options](mesures-options.json) · [Modèle original de Pollen](https://github.com/pollen-robotics/reachy_mini/tree/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/descriptions/reachy_mini/mjcf)
