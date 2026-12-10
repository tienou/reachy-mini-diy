# Orienter les 48 références dans AnycubicSlicerNext

> **[Biellettes Pollen sur MG90S — montage non fonctionnel](../../impression-mm/BIELLETTES-POLLEN-NON-FONCTIONNEL.md).** Les pièces spécifiques sont réservées à l’étude. Ne pas les commander ni les imprimer pour assembler le robot.

Importer le STL en millimètres à 100 % et réinitialiser sa rotation. « Tel quel » signifie poser le STL dans son orientation de fichier. Pour les rotations, utiliser les axes fixes du plateau, X puis Y, puis déposer la pièce sur le plateau. « Auto » correspond à la fonction d’orientation automatique d’AnycubicSlicerNext. Les valeurs sont pour **un exemplaire**. La colonne « Support » donne uniquement le PLA des supports normaux du tranchage retenu. Zéro indique que le trancheur n’en génère aucun. Le [CSV des mesures](tranchage-kobra-s1.csv) donne aussi la masse totale et le temps.

## Pièces communes et options

Sur l’ancien montage du haut-parleur, on peut aussi orienter uniquement `patte-hp-1.stl` puis la dupliquer pour obtenir les trois pattes.

| STL | Orientation depuis le fichier | Support normal (g) |
| --- | --- | ---: |
| `antenna_holder_l_3dprint-equipe.stl` | X 19,7878°, Y 24,6536° | 3,5 |
| `antenna_holder_r_3dprint-equipe.stl` | X 89,1326°, Y 36,3563° | 3,52 |
| `antenna_interface_3dprint.stl` | X 180°, face du palonnier sur le plateau | 0,03 |
| `body_down_3dprint-equipe.stl` | Tel quel | 10,59 |
| `body_foot_3dprint-equipe.stl` | Tel quel | 1,64 |
| `body_top_3dprint.stl` | Tel quel | 20,94 |
| `body_turning_3dprint-equipe.stl` | Tel quel | 20,44 |
| `bride-cartouche-pd.stl` | Tel quel | 0 |
| `cartouche-usbc-pd.stl` | Tel quel | 0,17 |
| `cassette_nfc.stl` | Tel quel | 0,13 |
| `chapeau_bride.stl` | X -42,0549°, Y -4,107° | 0,14 |
| `contreplaque-sans-retenue-radar.stl` | Tel quel | 42,83 |
| `contreplaque_henge_servo-equipe.stl` | Tel quel | 43,46 |
| `cou_avec_selle.stl` | Auto | 11,61 |
| `couvercle_DHT.stl` | Tel quel | 0 |
| `essai-facade-arriere.stl` | X -180° | 0,02 |
| `head_back_3dprint_repli.stl` | Y -90° | 23,9 |
| `head_front_3dprint_repli.stl` | Y 90° | 12,95 |
| `head_mic_3dprint.stl` | Auto | 4,96 |
| `insert-jack-35-m6.stl` | X -180°, Y 90° | 0 |
| `lens_cap_d30_3dprint.stl` | X 90° | 0,48 |
| `lens_cap_d40_3dprint-equipe.stl` | Auto | 1,29 |
| `monture_lunettes_chanfreinee.stl` | Y 90° | 6,25 |
| `obturateur-jack-35.stl` | Tel quel | 0 |
| `obturateur-voyant.stl` | Tel quel | 0 |
| `pastille_antenne_repli.stl` | X 180° | 0,69 |
| `patte-hp-1.stl` | X -162,7993°, Y -0,468° | 0 |
| `patte-hp-2.stl` | X -162,7994°, Y -0,468° | 0 |
| `patte-hp-3.stl` | X 17,2006°, Y 0,4681° | 0 |
| `platine-amovible-fusible-F1.stl` | Tel quel | 0,35 |
| `platine-amovible-fusible-F2.stl` | Tel quel | 0,5 |
| `platine_henge_servo-equipe.stl` | Tel quel | 50,77 |

## Montage à biellettes Pollen et variantes

| STL | Orientation depuis le fichier | Support normal (g) |
| --- | --- | ---: |
| `adaptateur-S1-40mm.stl` | X 180° | 0,61 |
| `adaptateur-S1-droit-40mm.stl` | X 180° | 0,48 |
| `adaptateur-S2-40mm.stl` | X 180° | 0,33 |
| `adaptateur-S3-40mm.stl` | X 180° | 0,52 |
| `adaptateur-S3-40mm-ecrou-loge.stl` | X 180° | 0,52 |
| `adaptateur-S4-40mm.stl` | X 180° | 0,61 |
| `adaptateur-S5-40mm.stl` | X 180° | 0,33 |
| `adaptateur-S6-40mm.stl` | X 180° | 0,33 |
| `bras-commun-S1-S6-40mm.stl` | X 180° | 0,78 |
| `coque-haute-poche-interieure.stl` | Auto | 21,58 |
| `corps-inferieur-28mm-tablette-integree.stl` | Tel quel | 31,77 |
| `couronne-superieure-couvercle-ajoure.stl` | Tel quel | 16,78 |

## Gabarit de réglage des chapes AliExpress

| STL | Orientation depuis le fichier | Support normal (g) |
| --- | --- | ---: |
| `gabarit-entraxe-85mm.stl` | Tel quel | 0 |

## Empilage avec guide JR

| STL | Orientation depuis le fichier | Support normal (g) |
| --- | --- | ---: |
| `Bride-HP-imprimer-3.stl` | Tel quel | 0 |
| `Jupe-supports-Pi-Servo-HP.stl` | Tel quel | 33,3 |
| `Plateau-guides-lacet.stl` | X 180° | 5,25 |
