# Chevauchements du montage à +8 mm

Ce relevé conserve le trajet initial du DHT22. Dans la variante qui dégage les six tiges, le trajet corrigé porte le jeu avec le Henge de 0,19 à 80,82 mm. Les positions des équipements sont identiques. [Contrôle après correction](mesures-fil-dht22-8mm.json)

Les intervalles sont en millimètres. Ils encadrent la plus petite translation du Pi ou du Henge sur un des axes X (profondeur), Y (largeur) ou Z (hauteur) qui sépare la paire, orientation conservée. Le signe donne le sens de la translation effectivement vérifiée. Le calcul conserve les fiches et les départs de fils du composant déplacé.

La borne basse provient des intervalles de matière rencontrés sur des droites parallèles aux trois axes. La borne haute est vérifiée en déplaçant le maillage complet et en mesurant que ses surfaces se séparent. En présence de plusieurs obstacles, chaque ligne est un essai indépendant. Une valeur « jeu » indique une distance positive entre pièces, suivie du manque pour atteindre 3 mm.

Le contrôle des jeux utilise la trajectoire enregistrée entière. Pour quantifier les interférences déjà détectées, les tableaux donnent le chevauchement maximal relevé sur les poses sondées dans chaque phase. Pour une paire mobile, le calcul reprend la pose de collision repérée et jusqu’à 17 poses réparties sur la phase. Une paire fixe conserve la même pénétration tout au long de la phase. Les relevés des pièces mobiles peuvent sous-estimer un maximum entre deux poses sondées.

## Montage qui dégage les six tiges

### Pi 4 équipé

| Pièce en regard | Descente | Dodo posé | Réveil |
|---|---:|---:|---:|
| Avant de la tête | 12,42–12,45 (+X) | 12,01–12,03 (+X) | 11,99–12,01 (+X) |
| Carter du MG90S S1 | 19,05–19,20 (-Y) | 19,05–19,20 (-Y) | 19,05–19,20 (-Y) |
| Carter du MG90S S2 | 14,25–14,39 (-Y) | 14,25–14,39 (-Y) | 14,25–14,39 (-Y) |
| Coque inférieure | 14,62–14,90 (+Z) | 14,62–14,90 (+Z) | 14,62–14,90 (+Z) |
| Coque supérieure du corps | jeu 0,69 / manque 2,31 | jeu 0,69 / manque 2,31 | jeu 0,69 / manque 2,31 |
| Cou | jeu 1,32 / manque 1,68 | ≥ 3 mm | ≥ 3 mm |
| Monture des lunettes | jeu 0,93 / manque 2,07 | jeu 0,93 / manque 2,07 | jeu 0,93 / manque 2,07 |
| S2 adaptateur | 2,06–2,15 (+Y) | jeu 0,12 / manque 2,88 | 2,01–2,06 (+Y) |
| S2 ecrou frein m3 | 2,34–2,54 (+Y) | 0,84–1,01 (+Y) | 2,71–2,76 (-Z) |
| S2 fixations m2 | jeu 3,01 / manque 0,00 | ≥ 3 mm | jeu 3,01 / manque 0,00 |
| S2 palonnier fourni | jeu 2,96 / manque 0,04 | jeu 2,96 / manque 0,04 | jeu 2,96 / manque 0,04 |
| S2 vis m3x16 | 2,69–2,79 (+Y) | 1,22–1,29 (+Y) | 1,26–1,32 (-Z) |
| dc15 a01 horn dummy 2/stewart link ball | jeu 2,26 / manque 0,74 | ≥ 3 mm | jeu 2,26 / manque 0,74 |

### Henge équipé

| Pièce en regard | Descente | Dodo posé | Réveil |
|---|---:|---:|---:|
| Carter du MG90S S3 | 17,71–17,80 (-Y) | 17,71–17,80 (-Y) | 17,71–17,80 (-Y) |
| Carter du MG90S S4 | 15,01–15,09 (+Y) | 15,01–15,09 (+Y) | 15,01–15,09 (+Y) |
| Coque inférieure | jeu 1,64 / manque 1,36 | jeu 1,64 / manque 1,36 | jeu 1,64 / manque 1,36 |
| Fil du DHT22 | jeu 0,19 / manque 2,81 | jeu 0,19 / manque 2,81 | jeu 0,19 / manque 2,81 |
| S3 adaptateur | jeu 1,61 / manque 1,39 | jeu 2,53 / manque 0,47 | jeu 1,54 / manque 1,46 |
| S3 fixations m2 | jeu 0,09 / manque 2,91 | jeu 0,09 / manque 2,91 | jeu 0,09 / manque 2,91 |
| S3 palonnier fourni | 0,36–0,39 (-X) | 0,35–0,39 (-X) | 0,37–0,39 (-X) |
| S4 adaptateur | jeu 2,99 / manque 0,01 | ≥ 3 mm | jeu 2,84 / manque 0,16 |
| S4 fixations m2 | jeu 1,22 / manque 1,78 | jeu 1,23 / manque 1,77 | jeu 1,23 / manque 1,77 |
| S4 palonnier fourni | jeu 0,67 / manque 2,33 | jeu 0,67 / manque 2,33 | jeu 0,67 / manque 2,33 |

## Premier essai

### Pi 4 équipé

| Pièce en regard | Descente | Dodo posé | Réveil |
|---|---:|---:|---:|
| Avant de la tête | 3,92–3,96 (+X) | 3,05–3,13 (+X) | 3,03–3,11 (+X) |
| Carter du MG90S S1 | 4,53–5,03 (-Y) | 4,53–5,03 (-Y) | 4,53–5,03 (-Y) |
| Carter du MG90S S2 | 3,12–3,23 (-Y) | 3,12–3,23 (-Y) | 3,12–3,23 (-Y) |
| Coque inférieure | jeu 2,92 / manque 0,07 | jeu 2,92 / manque 0,07 | jeu 2,92 / manque 0,07 |
| Coque supérieure du corps | jeu 2,57 / manque 0,43 | jeu 2,57 / manque 0,43 | jeu 2,57 / manque 0,43 |
| Plateau tournant | 0,40–0,50 (+Z) | 0,40–0,50 (+Z) | 0,40–0,50 (+Z) |
| Roulement 6012ZZ | jeu 1,78 / manque 1,22 | jeu 1,78 / manque 1,22 | jeu 1,78 / manque 1,22 |
| S1 adaptateur | 8,04–8,32 (-Y) | 8,03–8,15 (-Y) | 8,95–9,26 (-Y) |
| S1 fixations m2 | 8,73–8,97 (-Y) | 7,43–7,63 (-Y) | 8,73–8,98 (-Y) |
| S1 palonnier fourni | 6,55–6,58 (-Y) | 5,32–5,36 (-Y) | 6,56–6,59 (-Y) |
| S2 adaptateur | 7,55–7,58 (-Y) | 7,52–7,57 (-Y) | 7,51–7,57 (-Y) |
| S2 fixations m2 | 7,39–7,42 (-Y) | 7,28–7,41 (-Y) | 7,28–7,41 (-Y) |
| S2 palonnier fourni | 5,00–5,03 (-Y) | 5,00–5,03 (-Y) | 5,00–5,03 (-Y) |
| S2 vis m3x16 | 3,16–3,25 (-Y) | ≥ 3 mm | 3,17–3,24 (-Y) |
| Tige nº 2 | 16,77–17,51 (+Y) | 16,77–17,51 (+Y) | 16,77–17,51 (+Y) |
| coupure-servos-2815 | jeu 1,86 / manque 1,14 | jeu 1,86 / manque 1,14 | jeu 1,86 / manque 1,14 |
| dc15 a01 horn dummy 2/stewart link ball | 1,36–1,40 (-Y) | ≥ 3 mm | 1,22–1,29 (-Y) |
| prise radar | jeu 0,31 / manque 2,69 | jeu 0,31 / manque 2,69 | jeu 0,31 / manque 2,69 |

### Henge équipé

| Pièce en regard | Descente | Dodo posé | Réveil |
|---|---:|---:|---:|
| Arrière de la tête | 0,92–1,24 (+X) | 0,11–0,74 (+X) | 0,05–0,60 (+X) |
| Avant de la tête | 8,27–8,38 (-Z) | 8,34–8,39 (-Z) | 8,17–8,36 (-Z) |
| Carter du MG90S S5 | 22,15–22,35 (+Y) | 22,24–22,35 (+Y) | 22,24–22,35 (+Y) |
| Carter du MG90S S6 | 6,75–7,06 (-X) | 6,75–7,06 (-X) | 6,75–7,06 (-X) |
| Cou | 0,49–0,61 (-Z) | 0,53–0,61 (-Z) | 0,46–0,61 (-Z) |
| Fil du DHT22 | 10,66–10,90 (+Y) | 10,66–10,90 (+Y) | 10,66–10,90 (+Y) |
| S5 adaptateur | 4,53–4,59 (-Y) | 4,40–4,46 (-Y) | 4,59–4,62 (-Y) |
| S5 fixations m2 | 9,00–9,04 (-Y) | 8,06–8,10 (-Y) | 9,04–9,06 (-Y) |
| S5 palonnier fourni | 9,11–9,15 (-Y) | 9,04–9,15 (-Y) | 9,12–9,15 (-Y) |
| S6 adaptateur | 4,76–4,80 (-X) | 2,86–2,87 (-X) | 4,75–4,77 (-X) |
| S6 fixations m2 | 5,38–5,62 (-X) | 3,35–3,54 (-X) | 5,33–5,58 (-X) |
| S6 palonnier fourni | 5,26–5,29 (-X) | 3,34–3,36 (-X) | 5,24–5,27 (-X) |
| Tige nº 6 | jeu 3,02 / manque 0,00 | ≥ 3 mm | ≥ 3 mm |
| couvercle DHT | jeu 2,24 / manque 0,76 | jeu 2,24 / manque 0,76 | jeu 2,24 / manque 0,76 |

Les positions, les indices de pose et les translations testées pour obtenir 3 mm de jeu sur chaque paire figurent dans les [mesures détaillées](mesures-implantation-8mm.json).
