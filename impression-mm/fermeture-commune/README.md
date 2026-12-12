# Atelier Reachy • Logement intérieur de la caméra • Bêta 52

**Prototype expérimental.** AliExpress K utilise des cotes de chapes à vérifier. Pollen sur MG90S reste réservé à la simulation. Ne pas imprimer les bras Pollen pour un montage réel.

Remplacer ensemble **01-commun/facade-centrale.stl**, **01-commun/monture.stl** et **01-commun/Platine-camera.stl**. La surface extérieure d’origine et le pont noir droit de 10 mm sont conservés avec les deux cerclages à verres affleurants. Seul l’intérieur de la coque est aminci de 0,45 mm par rapport à la bêta 50. La platine avance la caméra de 0,75 mm et la sortie du câble la suit. La paroi mesure localement 0,40 mm avec un jeu nominal de 0,30 mm devant le fût de 13,8 mm. Le retrait est de 0,70 mm. Pour la Kobra S1, tranchage testé avec la face vers le haut et des couches de 0,20 mm. La lèvre a deux couches. Avant fixation, vérifier sur les pièces imprimées que la lentille reste libre et que les coins de l’image ne sont pas masqués.

[Coupe du nouveau logement de caméra](coupe-camera.png)

Présenter les verres de montre par l’avant, après insertion de la monture par l’intérieur. Le grand verre mesure Ø39 × 1 mm et le petit Ø29,5 × 1 mm. Les fonds des logements sont inclinés de 4,40° et 3,55° vers les côtés pour suivre le galbe. Prévoir un essai à sec avant fixation. Les verres affleurent les bords noirs dans la CAO avec un jeu radial de 0,22 mm. Une surépaisseur de colle sous un verre le ferait ressortir. Ne pas couvrir la caméra centrale. Son champ réel de 92° reste à confirmer.

Le jeu minimal mesuré en simulation entre la monture et le corps est de 2,15 mm ou plus en AliExpress et de 2,13 mm ou plus en Pollen. Les contrôles portent sur les poses enregistrées du dodo, du réveil et des émotions. Les tolérances de montage et de fabrication restent à vérifier sur pièces.

[Comparer les trois profils à la même échelle](cerclages.png)

La largeur nominale du ventre passe de 155 à 160 mm. Le raccord s’étend sur les trois parties du corps pour supprimer les bosses autour des bras. Le jeu minimal des bras et biellettes avec la coque haute est de 2,34 mm en AliExpress et de 4,66 mm en Pollen. Avec la jupe, les minima sont respectivement de 3,40 mm et 2,94 mm. Les mesures sont dans controles-galbe-160.json. Les réservations des quatre fixations de la Servo 2040 et du LTR-303 restent à vérifier à blanc.

[Comparer les deux galbes](comparatif.png) • [Voir le corps de profil](profils.png)

![Comparaison des surfaces à la même échelle](comparaison.png)

Le bleu est une couleur de contrôle. Les trois pièces de référence de Pollen Robotics, à savoir la coque haute et les deux demi-coques de la tête, ont été comparées octet par octet aux fichiers du dépôt officiel local. La vue du haut utilise la pose de repos de ce modèle. Les deux autres vues utilisent les maillages DIY simulés à la fin de la coupure de 120 s.

## Ce qui change

La tête porte sur le bord même du corps. Les quatre zones sont des parties du galbe, sans colonnettes, sans butées rapportées et sans collerette. Les flancs rejoignent la tête en recouvrement. Le dégagement arrière de la biellette nº 4 était rattrapé sur 16 mm de hauteur. Il est maintenant réparti sur environ 65 mm. Le profil de la paroi arrière reste décroissant en montant vers le bord.

La trajectoire présente la tête au-dessus du logement avant la dernière descente. La correction des six servos diminue progressivement avant la coupure. Au réveil, la consigne initiale est une levée de 12 mm. Le « oui » combine la flexion avec un recul progressif de consigne de 9,5 mm pour éviter le haut du corps. Le programme conserve les amplitudes demandées. Il laisse davantage de temps à la flexion.

## Contrôles sur la géométrie livrée

| Mesure | AliExpress K | Pollen sur MG90S |
|---|---:|---:|
| Largeur maximale du corps | 160,00 mm | 160,00 mm |
| Hauteur à la fin du réveil | 455,12 mm | 455,27 mm |
| Hauteur en dodo | 263,39 mm | 263,44 mm |
| Profondeur en dodo, antennes incluses | 203,91 mm | 202,61 mm |
| Relevés sur quatre zones, couple coupé | 120 sur 120 | 120 sur 120 |
| Retour au neutre | 0,068 mm et 0,114° | 0,061 mm et 0,109° |
| Poses du cycle complet | 6 474 | 6 284 |

Les mêmes pièces donnent une légère différence de posture. Le mouvement des antennes entières dépasse le pied. Les chiffres ci-dessus décrivent les positions stabilisées. La hauteur du corps et les dimensions du pied noir restent inchangées.

Deux contrôles se complètent. MuJoCo mesure les réactions sur des volumes convexes locaux dérivés du bord et de la tête. Les neuf actionneurs sont sans couple pendant le test de repos. Après la première seconde, trois itérations supplémentaires du solveur de friction limitent la dérive numérique au repos. Les articulations restent libres. Un deuxième calcul vérifie directement les triangles des STL dans quatre secteurs, pour chaque pose de repos enregistrée. Les modèles précédents présentaient environ 0,30 mm de vide arrière et 1,09 mm à l’avant. Les nouvelles surfaces arrivent en contact dans les quatre secteurs.

Le calcul de contact est souple. Le chevauchement numérique au repos disparaît en relevant verticalement la tête de moins de 0,06 mm. À la fin de la descente, ce déplacement équivalent peut atteindre 0,21 mm. Cela ne constitue pas une tolérance d’impression ni une mesure de déformation du PLA. Le décollement au réveil est progressif. Après séparation, aucune reprise de contact de la tête avec le bord n’a été détectée. Toutes les poses des six gestes et 1 527 poses du lecteur couvrant les 20 émotions et le « oui » ont été vérifiées.

La vue de face ne montre pas de jour traversant. Les contrôles de profil et en oblique sont consignés dans les relevés. À certains angles plongeants, le bord ne masque pas entièrement la mécanique. L’optique, les passages d’antenne et les ouvertures de capteurs restent présents. La fermeture ne constitue pas un joint étanche.

## Avant d’imprimer

1. Essayer à blanc une chape et un bras. La forme exacte des chapes AliExpress reste à vérifier. Sur le montage Pollen, garder une attention particulière au cône de la vis S4.
2. Imprimer les pièces en millimètres, à 100 %, en vérifiant les surplombs dans le trancheur. Les fichiers conservent leurs repères de conception. Pour les deux écrans, imprimer deux exemplaires du pont. Les prises, câbles et accessoires inchangés se montent comme dans le lot compact à deux écrans.
3. Vérifier les quatre portées avec de fines bandes de papier, tête soutenue, avant tout essai de coupure. Vérifier le retrait des lunettes, le glissement libre des fils et l’absence de point dur à la levée. L’essai réel reste à faire.

Les données de câblage sont fournies pour conserver les chemins de référence du montage compact. La branche jack optionnelle reste écartée. La trajectoire du faisceau dans le cou a été recalculée. La consommation, la rigidité des fils et les jeux de la visserie réelle restent à mesurer.

## Fichiers

- 01-commun regroupe les pièces partagées. Choisir ensuite 02-AliExpress-K ou 03-Pollen-etude.
- 04-cables contient les tracés de référence du câblage. Les segments de la tête sont dans son repère mobile.
- Dans le dossier complet de travail, 05-simulation contient les deux scènes MuJoCo et les mesures. Les géométries de simulation ne sont pas destinées à l’impression. Les séquences de positions sont dans poses.npz. Les chemins des scènes sont relatifs. La bêta 52 utilise les mêmes maillages et les trajectoires exportées pour les deux montages.

Modèles de Pollen Robotics et adaptations DIY de Varshil Gandhi et tienou, modifiés pour la fermeture sur le bord du corps. Licence matérielle CC BY-NC-SA 4.0. Voir NOTICE et licenses.
