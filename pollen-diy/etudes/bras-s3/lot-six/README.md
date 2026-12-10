# Six biellettes Pollen sur MG90S · prototype d’essai

> **[Biellettes Pollen sur MG90S — montage non fonctionnel](../../../../impression-mm/BIELLETTES-POLLEN-NON-FONCTIONNEL.md).** Les pièces spécifiques sont réservées à l’étude. Ne pas les commander ni les imprimer pour assembler le robot.

**Bêta 30.** Le [compartiment de 28 mm](../../../../impression-mm/biellettes-pollen/compartiment-28mm/) accueille les six biellettes Pollen, le Pi 4 et le Henge. Les mesures de la descente, du repos sans couple et du réveil accompagnent les STL.

## Montage antérieur sans le compartiment de 28 mm

**Décision du 8 décembre 2026. Attendre pour le lot de six et garder les chapes AliExpress.** Une position centrale dégage la Servo 2040 équipée des six biellettes, de la coque et du fil DHT22. Elle empiète sur le Pi 4 et le Henge. Les essais de déplacement du Pi dans le volume disponible laissent des collisions. [Réimplantation et contrôles du cycle](reimplantation-servo/README.md)

## Adaptateur S1 reprofilé et poche intérieure

L’[essai de rehausse du corps de 3 et 5 mm](petite-rehausse/README.md) chiffre la hauteur en dodo et les interférences du Pi 4 et du Henge avec la Servo 2040 centrée.

L'essai avec les deux STL modifiés confirme que les fixations M2 du palonnier S1 traversent le circuit imprimé à la descente et au réveil. Le carter fixe du MG90S touche aussi le circuit. Cette position de la Servo 2040 ne permet pas de commander les six biellettes avec confiance. [Rapport, mesures et STL d'étude](essai-s1-coque/README.md)

## Servo 2040 abaissée

Une descente verticale de 6 mm crée 3,7 mm de jeu avec l'avant de la tête au repos, mais le chevauchement de la carte équipée avec le carter S2 passe de 1,6 à 253 mm³. L'essai retenu pour le balayage décale le centre de la carte de +12,64 mm en X, −8,83 mm en Y et −4,23 mm en Z depuis la position latérale précédente, avec une nouvelle inclinaison. Les neuf fiches restent branchées. Les départs de fils ont une portion droite de 2 mm, puis suivent un arc de 12 mm de rayon nominal.

Au repos, l’ensemble carte, cadre et connectique garde 3,90 mm avec le carter S2 et 4,72 mm avec la coque avant de la tête. L'adaptateur S1 traverse le circuit nu de 1,6 mm en descente et au réveil. Un déplacement du cordon JR seul laisse subsister ce contact. [Coupe dans l'épaisseur du circuit](coupe-carte-abaissee.png)

| Éléments du montage abaissé | Minimum sur le cycle |
|---|---:|
| Carte équipée ↔ branche S2, carter compris | 3,86 mm |
| Carte équipée ↔ coque de la tête | 4,17 mm |
| Carte équipée ↔ branches S3 et S4 | ≥ 29,97 mm chacune |
| Carte équipée ↔ MakerMind et bague | 4,64 mm (12,41 mm dans l'essai précédent) |
| Contre-plaque évidée ↔ carte équipée | 3,47 mm |
| Nervures redessinées ↔ biellette S2 | 3,31 mm |
| Fil DHT22 ↔ mécanisme | 3,10 mm |

La [contre-plaque d'étude](contreplaque-abaissee-etude.stl) se relit comme un seul solide. Le dégagement de la nervure reprend la pose la plus proche de S2 pendant la descente. Les nervures gardent également 3,52 mm avec la bague du haut-parleur et 4,61 mm avec la coque du corps. Le montage complet reste écarté de l'impression. Les essais ont comparé 42 variantes locales et 14 implantations sur d'autres flancs. Chaque variante présente au moins un contact ou un jeu inférieur à la référence sur les poses de présélection.

Le calcul dynamique retrouve les quatre zones d'appui sur les 120 relevés sans couple et un retour au neutre à 0,059 mm et 0,112°. Les collisions des gabarits électroniques sont contrôlées séparément sur ces poses. [Mesures et variantes](mesures-carte-abaissee.json)

## Essai précédent sur le flanc, contre-plaque monobloc

| Éléments | Jeu minimal sur la descente, le repos et le réveil |
|---|---:|
| Carte avec ses prises, ses départs de fils et son cadre ↔ branche S3 | 23,60 mm (vis M3 × 18) |
| Même ensemble ↔ branche S4 | ≥ 29,97 mm (seuil de recherche 30 mm) |
| Même ensemble ↔ MakerMind et bague | 12,41 mm |
| Même ensemble ↔ contre-plaque redessinée | 3,20 mm |
| Goobay et départ USB ↔ biellettes S4 et S5 | ≥ 11,97 mm (seuil de recherche 12 mm) |
| Fil DHT22 ↔ mécanisme | 3,10 mm (adaptateur S4 en descente) |
| Haut-parleur et bague ↔ biellettes S1 / S6 | 5,82 / 3,88 mm |

Le [STL d’étude en coordonnées d’assemblage](contreplaque-monobloc-essai.stl) se relit comme un seul solide. Il reste un contact entre une nouvelle nervure et S2. Une seconde tentative avec une réserve autour du MG90S et de son palonnier ne reconnecte plus toutes les parties porteuses. Les sorties des cordons JR entrent également dans la course de S1 à la descente et de l’adaptateur S2 au réveil. Le départ USB touche la prise du radar optionnel. Cette variante reste exclue du ZIP d’impression.

MuJoCo retrouve quatre zones chargées à chacun des 120 relevés sur 120 secondes sans couple. Au réveil, la tête monte de 12,13 mm avec 0,04 mm de déport latéral sur cette première levée. L’écart final au neutre est de 0,059 mm et 0,112°. Les gabarits électroniques sont passifs dans la simulation dynamique. Le contrôle complémentaire des intersections sur le cycle détermine la décision d’achat. [Mesures détaillées](mesures-monobloc.json)

Le [script de recherche et de contrôle](../platine_monobloc.py) repart de la scène de l’étude précédente. Il relie les îlots de matière, compare les poses de carte, évide la contre-plaque et mesure les maillages. Le centre et le quaternion retenus sont archivés dans les mesures pour retrouver l’implantation.

## Pièces du prototype

| Branches | Adaptateur à imprimer | Montage simulé |
|---|---|---|
| S1 | S1, un exemplaire | Embase à 15°, écrou M3 de 2,4 mm, vis fraisée ramenée à 14,5 mm |
| S2, S5, S6 | S2-S5-S6, trois exemplaires | Même pièce pour les trois positions. Embase à 15°, écrou frein de 4 mm, vis fraisée ramenée à 16 mm |
| S3 | S3, un exemplaire | Embase à 60°, écrou frein et vis fraisée M3 × 18 |
| S4 | S4, un exemplaire | Embase à 0°, écrou M3 bas de 1,8 mm, vis fraisée ramenée à 13,5 mm. La bille est reculée de 2,4 mm le long de l’axe du servo. |

Les six rayons servo–bille font 40 mm et les biellettes Pollen mesurent 85 mm de bille à bille. Les longueurs des vis fraisées sont mesurées tête comprise. Le modèle réserve un palonnier double de 1,7 mm d’épaisseur. Pour S1, S2, S4, S5 et S6, les ailes du palonnier du MG90S doivent présenter deux trous à ±5,5 mm et être raccourcies à 15,9 mm hors tout. Vérifier le palonnier fourni avant de le couper. S3 conserve ses trous à ±9 mm. Les écrous simples de S1 et S4 demandent un dispositif de freinage adapté aux filetages une fois le montage réel vérifié.

La platine d’essai a un chanfrein sous l’appui de la Servo 2040 le plus proche de S4. Le retrait est de 34,8 mm³. L’anneau de matière contrôlé reste entier entre les rayons 1,15 et 2,40 mm sur 2,50 mm de profondeur, et la platine reste d’un seul tenant. Utiliser une vis M2,5 × 4 sous tête à cet emplacement avec un circuit de 1,6 mm. L’engagement modélisé est de 2,4 mm. La tenue dans le PLA reste à essayer.

## Mesures du cycle

| Borne inférieure en mm | Descente | Repos | Réveil |
|---|---:|---:|---:|
| Fil DHT22 – équipage S4, vis et écrou compris | 3,101 | 3,640 | 3,537 |
| Fil DHT22 – biellette S4 | 4,660 | 5,914 | 5,992 |

La coque, le capteur et le plan de passage GPIO–DHT22 sont ceux de la variante commune. La platine d’essai a uniquement un retrait de matière. La nouvelle fixation M2,5 est à 26,78 mm du fil. Le contrôle avec les autres pièces inclut un jeu minimal de 0,66 mm entre S4 et la fiche USB modélisée. À la descente, le chanfrein dégage la biellette S4 de la platine de 0,84 mm.

Les 120 relevés espacés d’une seconde montrent quatre zones du corps en appui avec les actionneurs coupés. La première levée atteint 12,13 mm et le retour final se situe à 0,059 mm et 0,112° du neutre du cycle. L’emprise finale en profondeur × largeur × hauteur est de 200,69 × 155,00 × 225,61 mm. MuJoCo contrôle les appuis de la tête. Les collisions des accessoires visuels ont été mesurées séparément sur les poses enregistrées. Les mesures portent sur la trajectoire échantillonnée et des géométries nominales.

## Obstacles pour le montage réel

- **Haut-parleur.** En dodo, S1 et S6 traversent même la couronne extérieure de la face avant du gabarit, entre les rayons de 23 et 25 mm. Les volumes témoins dans le cylindre complet sont de 321 et 353 mm³ au repos. La fiche du MakerMind RBS15750 publie Ø50 × 23,8 mm. La forme exacte de sa membrane, de son saladier et de ses cosses reste à relever. La meilleure des positions présélectionnées autour du support a aussi été contrôlée avec les maillages : reculer le haut-parleur de 14,3 mm suivant X crée un contact avec S3 à la descente. [Fiche du haut-parleur](https://www.makermind.fr/p/haut-parleur-mini-50mm-4-ohm-5w)
- **Fiche de la Servo 2040.** S5 pénètre le gabarit actuel de 16 × 14 × 10 mm au réveil (0,89 mm³ à la pose témoin). Un corps de fiche de 12 × 12 × 8 mm, dans la même orientation et au même point de raccordement, laisse au moins 3,49 mm à S5 et 1,63 mm à l’équipage S4. Il s’agit du volume de la fiche dans le repère du connecteur. La sortie du fil et son rayon de courbure dépendent du câble choisi.

Le rapport JSON conserve les paires par branche et par phase. Pour reproduire le contrôle, lancer `six_biellettes.py DOSSIER`, puis `controler_six.py DOSSIER PHASE`, `controler_deport.py DOSSIER PHASE NUMERO` et `controler_fils_six.py DOSSIER NUMERO` depuis le dossier parent de ce guide avec l’environnement Python du projet. Les phases sont `descente`, `repos` et `reveil`. Le lot d’essai sert aux vérifications avant achat.

## Essai avec la Goobay 66500 et déplacement du MakerMind

**Achat du lot de six en attente.** Le cycle rejoué comporte 516 poses de descente, 121 de repos et 1 850 de réveil. Les poses sont identiques à celles du précédent contrôle des six adaptateurs. Les 120 relevés en dodo donnent quatre zones chargées, servos coupés. La première levée verticale atteint 12,13 mm et le retour final est à 0,059 mm et 0,112° du neutre. Les accessoires sont contrôlés par balayage géométrique sur ces poses.

| Sortie de la Goobay dans le repère de la Servo 2040 | Jeu avec la biellette S5 au réveil | Autre contrainte observée |
|---|---:|---|
| Vers les connecteurs JR (+Y) | 2,047 mm au corps de fiche et 0,605 mm aux 12 premiers millimètres de cordon supposés droits | À la descente, 0,579 mm entre la fiche et la biellette S4 |
| Vers les broches des capteurs (−Y) | 4,979 mm au corps de fiche | Intersection de la fiche avec la vis M3 de S4 et avec le fil du DHT22 |

La fiche est modélisée à partir du plan Goobay. Le calcul place la base de l’embout métallique au bord de la carte, l’axe à 3,2 mm au-dessus du dessous du circuit, et réserve un cordon de Ø5,35 mm. La profondeur d’insertion réelle et la courbure du cordon restent à relever. La borne entre le fil du DHT22 et l’équipage S4 reste de 3,101 mm à la descente, 3,640 mm au repos et 3,537 mm au réveil. Le contact en −Y provient du volume de la nouvelle fiche. [Plan Goobay 66500](https://www.wentronic.com/media/perfion/perfion-product/66500_66501_Produkt-Datenblatt%23Product-Data-Sheet.pdf)

Le haut-parleur a été testé avec son enveloppe nominale Ø50 × 23,8 mm. Un deuxième calcul limite la matière à deux témoins de 0,5 mm d’épaisseur, la couronne avant entre les rayons de 23 et 25 mm et le disque arrière de Ø21 mm estimé sur la photo. Cela évite d’attribuer au saladier les collisions avec un cylindre plein. Les cosses et leurs soudures restent à mesurer. [Fiche MakerMind](https://www.makermind.fr/p/haut-parleur-mini-50mm-4-ohm-5w)

Dans la position d’origine, les témoins rencontrent S1 et S6 au repos. Un recul de 14 mm suivant X laisse seulement 1,26 et 0,76 mm respectivement entre les témoins et ces biellettes. Quatre essais en bas des flancs dégagent les deux biellettes sur le cycle mais le gabarit du HP empiète sur d’autres pièces. Par exemple, au centre (12, 52, 49) mm, membrane vers +Y, il traverse S2, la platine et le roulement. Les six positions présélectionnées dans le corps par recherche sur grille échouent également au contrôle de l’enveloppe. La recherche est discrète et ne démontre pas une impossibilité pour toute implantation.

Le script [controle_goobay_hp.py](../controle_goobay_hp.py) prend le dossier de la scène, le dossier des poses et le contrôle à effectuer. Lancer `usb`, `sites`, `hp`, `rebord` et `flancs` pour retrouver les essais. Les distances publiées sont des bornes numériques sur les poses enregistrées avec des pièces nominales.

## Servo 2040 réorientée et logement du MakerMind

**Décision pour le lot de six : attendre.** Sur la coque Pollen, avec les six MG90S de la plateforme, les bras de 40 mm et les biellettes de 85 mm, la fiche et le haut-parleur atteignent les jeux demandés dans le même prototype. La carte et ses fixations occupent cependant une partie du volume balayé par S3 et S4.

| Éléments contrôlés ensemble | Descente (mm) | Repos (mm) | Réveil (mm) |
|---|---:|---:|---:|
| Goobay + 12 mm de départ de câble ↔ biellette S5 | 9,490 | 9,931 | 6,671 |
| Goobay + départ de câble ↔ biellette S4 | 6,538 | 9,224 | 9,277 |
| Goobay + départ de câble ↔ fil du DHT22 | 3,179 | 3,179 | 3,179 |
| MakerMind + bague à trois oreilles ↔ biellette S1 | 5,825 | 5,825 | 5,824 |
| MakerMind + bague à trois oreilles ↔ biellette S6 | 3,881 | 3,881 | 3,885 |

La carte d’essai est décalée de (−5,77 ; +2,95 ; −1,44) mm par rapport à la carte d’origine. Les rotations extrinsèques X, Y, Z autour de son centre sont (+5,43° ; −14,59° ; +17,00°). L’USB part vers les broches des capteurs. Le HP est centré en (−10,83 ; −0,84 ; 93,39) mm dans le repère du corps. Le logement retourne la membrane et place ses oreilles de fixation du côté inférieur. Les mesures couvrent la fiche et le départ du câble Ø5,35 mm. Le chemin restant vers le Pi n’est pas qualifié dans cet essai rejeté.

Le gabarit de carte équipée rencontre le MG90S S3 ainsi que les adaptateurs S3 et S4. Le gabarit du MakerMind et la carte se recoupent également. Une vérification réduite au rebord avant et à un disque de Ø21 mm à l’arrière conserve un contact avec le gabarit de carte. L’essai de poche autour du logement enlève 277 mm³ à la platine qui reste d’un seul tenant. Il enlève 2 698 mm³ à la contre-plaque et sépare trois morceaux principaux d’environ 13,1, 8,1 et 0,66 cm³. Ces supports d’étude ne sont pas distribués pour impression.

Le cycle de la scène réassemblée conserve quatre zones d’appui pendant 120 s sans couple, une levée initiale de 12,13 mm et un retour à 0,059 mm et 0,112° du neutre. Les accessoires sont des gabarits passifs dans MuJoCo. La décision d’achat utilise aussi leurs intersections géométriques avec les maillages sur la trajectoire.

Le [script de l’étude](../implantation_six.py) exploite la scène des six biellettes et les poses du précédent contrôle Goobay. Pour reproduire la variante récapitulée, exécuter dans l’ordre les modes `champs`, `carte`, `hp`, `conjointe`, `hp`, `locale`, `course`, `bague`, `poches`, `cycle` et `reception`. La scène et les pièces de travail sont générées dans `build/six-pollen/implantation-commune`. La recherche a aussi comparé des retournements de carte et des implantations sur le flanc opposé.
