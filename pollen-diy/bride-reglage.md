# Bride du faisceau dans le cou

La selle est intégrée au cou. Le chapeau s’enlève pour poser la gaine par le côté et régler sa longueur en extension. Les quatre fils Grove du PN532 descendent dans la gaine Ø9 mm avec l’USB. Le coaxial NFC reste dans la tête entre le lecteur et l’antenne. Pollen emploie une bride à deux vis et règle la longueur tête levée. [Guide Pollen, étape 42](https://huggingface.co/spaces/pollen-robotics/Reachy_Mini_Assembly_Guide/resolve/main/assets/step42.jpg)

![Bride montée et vue éclatée de la selle, du chapeau et des vis](bride-reglage.png)

## Réglage du prototype Pollen à tête centrée

Mesurer **165,0 mm de gaine Ø9 mm** depuis le premier repère bas jusqu’au centre de la bride, tête soutenue au maximum. Cela donne **1,32 mm de longueur libre supplémentaire** par rapport à la bêta 10. Les fils NFC passent dans la gaine avec l’USB. Dans les axes de la scène au neutre, les trois centres du passage bas sont (46,15 ; 35,94 ; 106,65), (45,15 ; 42,14 ; 113,35) et (44,40 ; 49,37 ; 121,89) mm. La branche solidaire de la tête, du centre de la bride au dernier repère, mesure 36,82 mm. La tenue de la reprise basse et le rayon de courbure de 4,94 mm demandent un essai avec la gaine assemblée. [Jeux mesurés pendant les gestes et le dodo](repli-dodo.md)

## Pièces et montage de la variante compacte antérieure

1. Imprimer le [cou avec sa selle](pieces/platine/cou_avec_selle.stl) et le [chapeau](pieces/platine/chapeau_bride.stl). Présenter les deux vis autotaraudeuses à tête ronde Ø2 × 6 mm. L’entraxe est de 16,8 mm, les avant-trous de Ø1,6 mm et le passage dans le chapeau de Ø2,3 mm. Les vis représentées dans la scène servent au contrôle de leur encombrement.
2. Présenter le faisceau réel. La gorge évasée serre la gaine sur 3,2 mm au centre. Les deux faces d’arrêt limitent la fermeture à Ø8,9 mm nominal. Mesurer la gaine assemblée et essayer la tenue sur une chute. Une gaine qui glisse ou qui s’écrase demande un chapeau adapté. Garder la jonction Grove au-dessus de la bride et les fiches en dehors de la gorge.
3. Placer et soutenir la tête à la hauteur de réglage, servos hors tension, avant la fermeture de la coque et la pose de la nappe et du servo d’antenne gauche. L’accès d’un tournevis droit de 65 mm traverse leur volume sur la CAO assemblée. Le réglage se fait pendant le montage.
4. Suivre la gaine au mètre souple depuis le repère bas et tracer une marque à **185,3 mm**. Aligner la marque avec le milieu du chapeau et serrer progressivement les deux vis. La cote suit l’axe de la gaine. La portion au-dessus de la bride jusqu’au dernier repère de tête mesure 36,82 mm. Prévoir séparément les longueurs jusqu’aux connecteurs.
5. Le repère bas est le point **(55,27 ; 31,52 ; 97,34) mm**, dans les axes de la scène en pose initiale. La gaine remonte par **(51,16 ; 37,94 ; 110,86)** puis **(46,90 ; 45,42 ; 127,08)**. Ces points définissent la reprise dans le corps. L’essai suppose qu’elle maintient la gaine sur place. Marquer aussi le bas de la gaine pour détecter son glissement.
6. Accompagner la descente puis la remontée à la main. Vérifier la boucle côté biellette nº 2, les repères de gaine et l’absence de traction sur les fiches. Le rayon minimal de flexion admissible doit être vérifié sur le câble USB effectivement monté.

## Mesures de la révision précédente à 176,7 mm

Le [contrôle du repli et des gestes expressifs](repli-dodo.md) donne les résultats avec le réglage de 185,3 mm.

La hauteur de réglage est de **+50,50 mm** par rapport à la pose de référence horizontale, soit 200,07 mm à l’origine du repère de tête. Le pas suivant de 0,05 mm dépasserait la butée du troisième axe. Les MG90S en charge maintiennent +46,10 mm en simulation. La tête soutenue au point géométrique haut laisse 13,29 mm de longueur disponible en plus du chemin modélisé sans boucle latérale.

| Éléments | Jeu minimal sur les 3 154 poses |
|---|---:|
| Gaine et coque | ≥ 3,30 mm |
| Gaine et nappe reSpeaker | ≥ 3,54 mm |
| Gaine et biellette nº 2 | ≥ 3,99 mm |
| Bride assemblée et biellette nº 3 | ≥ 3,92 mm |
| Bride et coque arrière | ≥ 4,78 mm |
| Coaxial NFC et coque avant | 3,50 mm |
| Branche Grove libre et lecteur, hors prise | 3,70 mm |

Le calcul inclut 1 pose de réglage manuel, 1 341 poses du cycle avec réveil et 1 812 poses de montée et de descente motorisées. Le plus petit rayon de courbure à l’axe atteint **5,75 mm** sur le cycle. C’est le point à qualifier avec le câble réel. Les trois jeux du Pi, du haut-parleur et du Henge restent respectivement de 3,901 mm, 3,920 mm et 3,530 mm.

Sur 120 relevés en dodo avec le couple coupé, 100 montrent quatre zones du corps en charge, dont le dernier relevé. La tête occupe avec le corps et les antennes **178,27 × 155,00 × 229,10 mm**. La levée verticale de réveil atteint 12,09 mm, avec 0,37 mm de dérive latérale sur les cinq premiers millimètres. La séquence nominale de réveil termine à 15,19 mm du neutre. L’objectif de 155 × 155 mm et le retour au neutre restent ouverts. [Rapport numérique](mesures-bride-mg90s.json)

## Rejouer le contrôle

Depuis la racine du dépôt, avec l’environnement MuJoCo du projet, lancer la commande suivante.

```text
python pollen-diy/essai_repli.py --rapport pollen-diy/mesures-repli-mg90s.json
```

Le calcul ferme les six biellettes à la hauteur de réglage géométrique, puis rejoue la montée motorisée et le cycle dodo/réveil avec les neuf MG90S. Il immobilise la longueur et la tangente de la gaine au centre de la bride. Il compare le diamètre extérieur aux parois, biellettes, rotules, palonniers et équipements, sur les poses enregistrées. Les surfaces de serrage et les points d’ancrage sont des contacts voulus. La masse des pièces ajoutées, la souplesse réelle des fils, la friction dans la bride et les tolérances d’impression restent à caractériser sur le prototype.
