# Reachy • SparkFun Micro SEN-21336 dans le dos de tête

**Commencer par 01-Essai-SEN-21336, seul.** Sur la Kobra S1, ce petit gabarit permet de contrôler le trou, les guides et la fiche avant d’imprimer le grand dos. Pièces communes aux montages Pollen et AliExpress sur tête DualEye V2 avec verres, sans NFC.

![Support, vis et fiche Qwiic vers le cou](Montage.png)

| Projet Kobra S1 | Estimation PLA | Durée normale |
|---|---:|---:|
| 01-Essai-SEN-21336, gris | 3,00 g | 17 min 36 s |
| 08B-Dos-tete-SEN-21336, blanc | 99,37 g | 4 h 06 min 15 s |

Le 01 est un coupon, à ne pas monter dans la tête. Une fois l’essai concluant, le 08B remplace le dos du GY-521 ou du GY-601N1 et son ancienne bride. Le support est intégré au 08B. Ne pas imprimer ces anciens dos en plus. Les STL conservent les coordonnées du robot, les projets 3MF fournissent l'orientation d'impression. Aucun changement de façade, de toit ou de support d’antenne.

## Essai à blanc et ordre de montage

1. Repérer la [SEN-21336](https://www.sparkfun.com/sparkfun-micro-6dof-imu-breakout-lsm6dsv16x-qwiic.html). Son PCB fait 19,05 × 7,62 mm. Le trou unique de Ø3,048 est centré à 2,54 mm du petit bord opposé à la prise. Cotes et implantation relevées dans le [fichier EAGLE de SparkFun](https://cdn.sparkfun.com/assets/3/0/6/f/0/SparkFun_Micro_6DoF_LSM6DSV16X.zip). La SEN-21325 standard ne convient pas.
2. Enlever les supports d'impression. Sur le gabarit, vérifier l'appui sans contrainte du circuit. La largeur entre guides est de 8,22 mm, soit 0,30 mm de jeu par côté. Le fond est dégagé sous les cavaliers de configuration. Vérifier la planéité et l'absence de contact avec les soudures.
3. Préparer l’avant-trou Ø2,05 sur le gabarit vide pour un taraudage M2,5. Utiliser une vis M2,5 × 8 mm sous tête, tête basse non fraisée, Ø5 mm et hauteur 1,95 mm maximum. Pour une carte de 1,6 mm, engagement de 6,4 mm dans un trou borgne de 6,95 mm. Vérifier la profondeur imprimée, la longueur sous tête et l’épaisseur réelle du PCB. La vis doit presser seulement la portée prévue. Contrôler que la tête ne touche aucune pastille ou piste exposée. Ne jamais forcer ni faire fléchir la carte.
4. Sur le dos définitif, travailler avant pose de la façade, de la reSpeaker, du toit, du servo d’antenne droit, de son support et de JR17. Introduire la carte par la face ouverte, environ 5 mm au-dessus des appuis, puis la descendre entre les guides. Puce vers le toit, fiche vers le centre du cou. Engager la vis à la main dans le taraudage préparé. Pour le serrage final, utiliser une petite clé coudée adaptée à l’empreinte. Une vis à six pans creux à tête basse est à privilégier. Dans le modèle, la branche horizontale de la clé de section jusqu’à 2,6 × 2,6 mm passe à 8–11 mm au-dessus du PCB côté appui, sur ±32° depuis l’avant. Le tournevis droit rencontre la coque et les éléments installés au-dessus.
5. Connecter le [cordon Qwiic 500 mm PRT-17257](https://www.sparkfun.com/flexible-qwiic-cable-500mm.html) sur la carte, sans tirer sur les fils. Une course rectiligne de 6 mm devant la prise est prévue. Diriger les quatre fils vers la gaine existante du cou. Les séparer de la nappe et éviter toute traction sur le JST. Passer les autres éléments et actionner doucement le cou à la main, hors tension, avant fermeture.
6. La seconde fiche du cordon est aussi une JST-SH Qwiic. Côté Pi, prévoir la jonction au faisceau I²C 3,3 V existant ou un adaptateur Qwiic compatible. Une telle fiche ne va pas directement sur les broches du Pi. Vérifier le [brochage SparkFun](https://www.sparkfun.com/qwiic) avant raccordement, noir GND, rouge 3,3 V, bleu SDA, jaune SCL. Conserver le second cordon du panier pour le LTR-303. Ne pas couper à la longueur des tracés locaux.
7. La carte est tournée de +90° autour de Z par rapport aux coordonnées du fichier EAGLE. Le grand axe du PCB vers la prise pointe vers +Y du repère de la tête. Vérifier les axes de mesure et le zéro en logiciel avant d’activer une correction de mouvement. Ce lot ne modifie pas le pilote du Pi.

## Contrôles numériques

![Carte et trajet jusqu’au faisceau dans la tête ouverte](Ensemble.png)

| Élément voisin | Quatre fils | Embase et fiche | Minimum de la zone ajoutée |
|---|---:|---:|---:|
| Nappe DualEye | 25,46 | 25,75 | 24,92 |
| Alimentation DualEye | 1,28 | 16,55 | 1,28 |
| Nappe reSpeaker | 12,81 | 11,32 | 11,32 |
| Cordon reSpeaker | 5,00 | 8,43 | 5,00 |
| XIAO | 19,48 | 18,27 | 18,27 |
| Cordon vidéo | 2,91 | 10,43 | 2,91 |
| JR17 | 10,91 | 11,09 | 10,42 |
| Cou solidaire de la tête | 10,90 | 13,66 | 2,19 |

Distances en mm sur volumes nominaux, en incluant le VL53L7CX optionnel. Le point le plus serré est entre deux isolants fixes à la jonction du faisceau. L’insertion de la fiche garde 1,99 mm avec le dos et 3,16 mm avec le cordon reSpeaker. Le support prend appui sur la coque et le PCB à dessein. La vis mord dans l’avant-trou. Les extrémités des fils entrent dans le surmoulage modélisé.

Les quatre fils sont modélisés à Ø0,90 mm. Le plan de câble lié par SparkFun cite des longueurs différentes et une gaine PVC. Cette section reste une hypothèse pour le cordon souple en silicone. La simulation suppose une fiche dépassant de 4 mm, largeur 6,5 mm, hauteur 3 mm. Sur 27 décalages du départ de câble de ±0,30, ±0,35 et ±0,25 mm, la borne de jeu avec les voisins fixes reste à 0,64 mm en incluant 0,075 mm de surépaisseur radiale et 0,02 mm de réserve numérique. Le rayon minimal de trajectoire vaut 3,83 mm au nominal et 2,44 mm dans les variantes. Contrôler la souplesse et les dimensions du cordon reçu.

Les 20 séquences enregistrées par montage incluent les émotions, le dodo et le réveil. Relecture cinématique MuJoCo de 47 693 positions Pollen et 78 410 AliExpress. Aucune paire détectée sous le seuil de recherche de 4 mm avec les pièces en mouvement relatif, tolérance de 0,02 mm. La gaine mobile de Ø9 mm est traitée séparément sur 3 304 et 3 494 positions. Marge minimale de 1,01 mm aux extrémités des quatre fils par rapport au bord de la gaine.

Les tronçons dans la tête font 17,6 à 18,8 mm jusqu’à la gaine. La ligne centrale de la gaine mesure environ 190 mm. Le tronçon final côté Pi, le remplissage interne fil par fil et les courbures réelles ne sont pas validés. Les contrôles ne remplacent pas un essai d’impression, de serrage et de câblage réels.

Les deux projets ont été tranchés puis relus, une pièce par plateau. Les données de contrôle sont dans Controles. Le dossier Source permet de régénérer les pièces avec Python, numpy et manifold3d en exécutant `python support_micro.py dos-tete-origine.stl STL-regeneres` dans ce dossier. Le dos d'origine est fourni uniquement pour le calcul. Géométrie dérivée de Reachy Mini, Pollen Robotics, avec adaptations DIY, sous CC BY-NC-SA 4.0. Voir NOTICE et licences.
