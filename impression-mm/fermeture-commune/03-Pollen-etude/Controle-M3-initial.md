# Reachy Mini DIY · Fixation haute S4 et vis M3 × 18 mm

**Garder les six vis entières sur le nouveau cou.** Le modèle conserve les six bras en miroir, les biellettes de 85 mm et les entraxes moteur–rotule de 40 mm. La cible de 2 mm est atteinte entre les yeux et le plastique du cou. La distance minimale calculée entre l’œil S4 et sa vis est de 1,274 mm, soit 0,726 mm sous la cible.

## Cotes établies

L’étape 25 du guide de Pollen indique six vis M3 × 18 mm à tête fraisée cruciforme pour fixer les biellettes sous la tête. Seeed annonce douze vis KM3 × 18 mm en acier au carbone nickelé dans le kit 100026625. La coque de tête d’origine est livrée avec six écrous intégrés. [Étape 25 de Pollen](https://huggingface.co/spaces/pollen-robotics/Reachy_Mini_Assembly_Guide/resolve/main/assets/step25.jpg) · [Fiche du kit](https://www.seeedstudio.com/KM3x18mm-p-6855.html) · [Fiche de la coque](https://files.seeedstudio.com/Bazaar/product_pdf/100052374.pdf)

Le diamètre maximal de la tête, sa hauteur exacte, son angle et les tolérances du lot Pollen restent inconnus. Le calcul principal utilise une vis de longueur totale 18 mm avec tige Ø3 mm et cône extérieur de 90°, Ø6 mm, hauteur 1,50 mm. Un deuxième calcul avec enveloppe Ø5,6 mm et hauteur totale de tête 1,65 mm donne le même minimum à trois décimales. Ces dernières cotes viennent d’une M3 DIN 965 prise pour comparaison. [Table dimensionnelle](https://static.mercateo.com/a0/a9ebb46da4d94f64a151322fe6150be5/pdf/tds_din_965.pdf)

## Modifications

L’axe S4 est recalé en conservant le centre de la bille. Dans le repère local initial de la bille, la direction est proportionnelle à (0,115042 ; −0,003108 ; 1). Le logement d’écrou et sa portée suivent l’axe. Les quatre sorties des pointes S1, S2, S5 et S6 sont dégagées à Ø3,5 mm après les logements d’écrou. Le chevauchement avec le plastique passe de 0,79 à 2,66 mm³ selon la vis à zéro dans les quatre cas. L’écart minimal entre vis voisines est de 7,57 mm.

Sur le cou précédent, 15,5 mm de longueur totale supprimeraient géométriquement les quatre dépassements dans le profil principal. L’engagement utile dépend des écrous réels et de la fin de filetage. Le nouveau cou évite cette opération et préserve toute la longueur.

## Essais S4

| Variante | Jeu tête de vis / œil | Autre limite |
| --- | ---: | --- |
| Axe précédent | 1,259 mm | Longueur complète à vérifier sur la pièce précédente |
| Axe corrigé, M3 × 18 | 1,274 mm | Cou / œil à 2,090 mm |
| Tête réduite Ø4 mm | 1,277 mm | Gain de 0,003 mm |
| Cône de 60° | 1,436 mm | Profil hypothétique |
| Tête décalée de 1,2 mm | 2,123 mm | Rondelle Ø4 mm à 1,020 mm |
| Bille retournée | 2,550 mm | Appui Ø4 mm à 1,020 mm |

La vis entière et la tête seule donnent le même jeu critique. La coupe du filetage libre modifie la position de la pointe. L’angle de la biellette au voisinage du cône détermine le jeu recherché.

## Rejeu de 5 450 poses

| Phase | Jeu minimal S4 |
| --- | ---: |
| Descente | 1,666 mm |
| Repos | 1,842 mm |
| Réveil | 1,274 mm |
| Oui, amplitude de contrôle | 1,274 mm |
| Non, amplitude de contrôle | 1,274 mm |
| Curiosité, amplitude de contrôle | 1,713 mm |
| Catalogue des 20 émotions et du oui | 1,515 mm, colère |

Les quatre zones d’appui sont présentes aux 120 relevés de repos sans couple. Le retour au neutre est à 0,06 mm. Le modèle garde la masse globale de référence de la tête et les trajectoires initiales. Le pied court et les dimensions extérieures restent ceux de l’étude précédente. Le moteur de calcul des articulations utilise son pied de référence, plus haut de 7 mm. La hauteur du robot assemblé est donc calculée avec le fond du pied court, à 263,36 mm au repos et 455,22 mm éveillé.

Cette archive est une variante d’étude. Les jeux correspondent aux poses échantillonnées sur maillages nominaux. Ils ne tiennent pas compte des défauts d’impression, du jeu réel des MG90S et de la dérive de l’orientation des rotules. Le réglage initial des biellettes et la géométrie des têtes de vis doivent être vérifiés au montage.
