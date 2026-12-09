# Imprimer Reachy sur l’Anycubic Kobra S1

Les **48 références** de l’inventaire, variantes et prototypes compris, ont produit du G-code sur la Kobra S1. Les supports activés étaient de type **normal**. Pour **10 références**, le trancheur dépose **0 g de support** et ne signale aucun trait de pont externe dans l’orientation retenue. Plusieurs grandes pièces ont besoin d’un appui dès les premières couches.

[Résultats et orientations des 48 STL, format CSV](tranchage-kobra-s1.csv)

## Les pièces à orienter en priorité

Rotations autour des axes du plateau, à partir du STL dans son orientation d’origine. Appliquer X, puis Y, puis Z, et déposer la pièce sur le plateau. Les grammes indiqués sont ceux des **supports**, pour un exemplaire.

| Pièce | Position dans le trancheur | Supports normaux | Ce qui motive le choix |
|---|---|---:|---|
| Interface de moyeu MG90S | Retourner de 180° autour de X, face du palonnier sur le plateau | 0,03 g | Première couche d’environ 176 mm². Le tranchage prévoit 0,82 g au total et 4 min 8 s par moyeu. |
| Plateau fixe avec le nouveau guide JR | Retourner de 180° autour de X | 5,25 g | Dans le sens du STL, il faut 20,40 g. Retourné, la première couche de la pièce occupe environ 1 659 mm². |
| Jupe intégrant les supports du Pi, de la Servo 2040 et du haut-parleur | Poser le STL tel quel | 33,30 g | La retourner monte les supports à 155,27 g. Une paroi démarre en l’air à 5,8 mm du plateau si l’on supprime les supports. |
| Avant de la tête | Coucher sur le flanc, Y +90° | 12,95 g | La pose initiale retenue par le calcul géométrique demandait 46,42 g. Vérifier les points de contact des supports sur la finition de la joue. |
| Arrière de la tête | Coucher sur le flanc, Y −90° | 23,90 g | La face d’appui du modèle représente environ 136 mm² sur la première couche, avant ajout des supports. |
| Bras commun aux six MG90S | Retourner de 180° autour de X, bras à plat | 0,78 g | Environ 94 mm² de matière sur la première couche. L’impression sur chant économiserait seulement 0,15 g et changerait l’orientation des couches au moyeu. |
| Contre-plaque avec ou sans retenue radar | Poser le STL tel quel | 43,46 / 42,83 g | Le trancheur génère un trait de pont d’environ 42 mm en désactivant les supports. |
| Platine du Henge et de la Servo 2040 | Poser le STL tel quel | 50,77 g | Le trait de pont le plus long atteint environ 65 mm avec les supports désactivés. |

### Pièces qui passent le tranchage sans support

- Gabarit d’entraxe AliExpress, bride de la cartouche PD, couvercle du DHT22, bride de haut-parleur à imprimer trois fois et les deux obturateurs (jack et voyant) dans le sens du STL.
- Insert de jack M6 tourné de X −180° puis Y +90°.
- Trois pattes de haut-parleur orientées sur leur face plane, avec les rotations précises indiquées dans le CSV.

Les variantes ne s’additionnent pas toutes dans un montage. Pour les pièces parcourues par un fil, les appuis classiques doivent rester accessibles à la pince. Débarrasser le canal de tout résidu avant de tirer le cordon.

### Pourquoi conserver les supports du plateau JR et de la jupe

Dans le G-code sans support du plateau retourné, une extrusion commence à **Z = 0,6 mm**, à environ **23 mm** de la matière de la couche précédente. Un trait de type *Bridge* atteint **67,8 mm** à Z = 1,2 mm. Pour la jupe, un départ de paroi externe à Z = 5,8 mm se situe à environ **51 mm** de la couche précédente. Au démarrage de ces traits, aucune extrusion déjà déposée sur la couche courante n’a été trouvée dans le voisinage immédiat de 1,2 mm.

Pour le plateau, le retournement économise **15,15 g de supports** sans modifier les portées annulaires, les trois passages de fils ni le nouveau guide JR. Une découpe horizontale de la portée ou l’ajout de matière dans le passage demanderait une nouvelle vérification du roulement et de la rotation.

## Conditions et portée des mesures

- AnycubicSlicerNext 2.0.0.7, profil du projet Kobra S1, buse de 0,4 mm, PLA de 1,75 mm, couches de 0,20 mm, trois périmètres, remplissage de 15 %, bordure automatique et seuil de support du profil à 30°.
- **268 tranchages des versions actuelles**, dont 12 pour comparer les six orientations du nouveau moyeu MG90S, avec et sans supports. Chaque orientation retenue a été tranchée deux fois, avec et sans supports normaux. Des rotations supplémentaires ont été comparées pour les grandes pièces et le bras. Chaque ligne du CSV conserve l’empreinte SHA‑256 du STL analysé.
- La masse des supports comprend les cordons de support et d’interface classés comme tels dans le G-code. Le total de filament est celui du trancheur. La surface de première couche est estimée à partir du volume des cordons du modèle, bordure et support exclus. Le choix de pose écarte les contacts minimes lorsque d’autres faces offrent un appui suffisant.
- La longueur *Bridge* mesure le plus long tracé externe presque rectiligne ainsi classé par le trancheur. La portée réellement libre dépend de la matière déjà présente sous le trait. Les distances aux couches précédentes ont été contrôlées dans le G-code du plateau et de la jupe, sur une grille de 0,2 mm.
- Résultats de tranchage. L’adhérence, la résistance du bras en PLA, le retrait des supports dans les cavités et l’état de surface restent à vérifier à l’impression.
