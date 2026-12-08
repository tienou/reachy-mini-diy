# Rehausser légèrement le corps

## Corps à +9 mm, Pi et Henge dégagés des six carters MG90S

**La commande des six biellettes Pollen reste en attente.** Le pied conserve sa largeur de 155 mm, la Servo 2040 sa position centrale inclinée de 3°, et le MakerMind son emplacement dans la coque. Le déplacement du Pi 4 et du Henge dégage les carters. Plusieurs biellettes traversent encore les volumes équipés des deux cartes.

| Éléments contrôlés | Distance entre surfaces |
|---|---:|
| Pi 4 équipé et carter S1 | 39,35 mm |
| Pi 4 équipé et carter S2 | 41,39 mm |
| Henge équipé et carter S3 | 26,14 mm |
| Henge équipé et carter S4 | 44,56 mm |

Le cordon du DHT22 part du GPIO relocalisé et rejoint le capteur sur le flanc avant. Son trajet de 90,65 mm laisse 54,09 mm au Henge et au moins 3,38 mm à la coque à la descente, en dodo et au réveil. Le contrôle porte sur l’enveloppe Ø2,4 mm. Les 7 mm de raccordement à chaque bout sont contrôlés contre toutes les pièces sauf le connecteur auquel ils sont destinés.

En fin de dodo, le Pi équipé touche notamment les biellettes nº 5 et nº 6. Pour dégager la nº 5 en déplaçant le Pi selon un seul axe, la plus petite translation est encadrée entre 28,92 et 29,15 mm. Pour la nº 6, elle est comprise entre 22,81 et 23,06 mm. Ces mesures traitent chaque paire séparément. Le Henge rencontre aussi les biellettes nº 2 et nº 3.

Pour dégager le Henge de la biellette nº 2 en fin de dodo, la plus petite translation selon un seul axe est comprise entre 9,70 et 10,04 mm. Pour la nº 3, elle est comprise entre 4,19 et 4,22 mm.

Le modèle donne quatre zones chargées pendant les 120 relevés à une seconde d’intervalle, servos coupés. La hauteur en dodo est de 234,61 mm. Au réveil, l’écart final au neutre atteint 0,058 mm et 0,111°.

L’essai de recherche avec le GPIO libre a évalué quatre orientations de sortie des câbles du Pi, 664 rotations par variante et 224 292 centres sur une grille de 2 mm. Aucune pose échantillonnée n’a passé le filtre de 3 mm sur les 90 points du Pi équipé. Cette recherche discrète laisse ouvertes les implantations intermédiaires.

Les géométries d’encombrement de l’électronique servent à mesurer les collisions sur la trajectoire MuJoCo. Le solveur peut donc faire descendre et remonter la tête même si un composant empêche le mouvement sur le robot physique. [Trajet du fil et positions des équipements](fil-dht22-9mm.json) · [Mesures de la variante à six carters dégagés](mesures-implantation-9mm.json)

## Corps à +8 mm, MakerMind fixe, Pi éloigné de S5/S6 et Henge éloigné de S1/S2

La Servo 2040 reste centrée et inclinée de 3°. Le haut-parleur et sa bague reprennent la pose du premier essai à +7 mm, translatée de 1 mm avec la coque. Deux implantations complètes ont été rejouées avec les six biellettes. Aucune ne conserve 3 mm entre toutes les pièces du robot.

Dans la variante qui dégage les six tiges, le Pi reste à au moins 10 mm des branches S5/S6 et le Henge à au moins 10 mm des branches S1/S2. Le jeu minimal des tiges atteint 4,48 mm avec le MakerMind, 4,70 mm avec le Pi et 3,90 mm avec le Henge. Les quatre équipements gardent au moins 3,09 mm entre eux.

Le cordon du DHT22 part du GPIO du Pi dans sa nouvelle position et rejoint le capteur sur le flanc avant. Ses 149 mm de trajet modélisé laissent **80,82 mm entre le cordon et le Henge équipé**, contre 0,19 mm sur l'ancien trajet. Le point le plus serré se trouve à la descente, près de la biellette nº 6. Le tableau donne les bornes inférieures du jeu, arrondies vers le bas.

| Phase | Jeu minimal du cordon | Pièce la plus proche |
|---|---:|---|
| Descente | 3,06 mm | Biellette nº 6 |
| Dodo, servos coupés | 3,11 mm | Pi 4 à la sortie du GPIO |
| Réveil | 3,11 mm | Pi 4 à la sortie du GPIO |

Le contrôle utilise une enveloppe de cordon de Ø2,4 mm. À chaque extrémité, les 7 mm de raccordement sont exclus uniquement du contrôle contre leur propre connecteur. Toute la longueur est contrôlée contre les autres pièces. La marge de 0,06 mm au-delà de la cible à la descente suppose que le fil réel reste sur le trajet modélisé. [Trajet du fil et positions des composants](fil-dht22-8mm.json) · [Mesures du cycle avec le cordon corrigé](mesures-fil-dht22-8mm.json)

Le Pi équipé traverse les carters S1/S2 et la coque. Le Henge équipé traverse les carters S3/S4. Pour séparer le Pi du carter S1 par translation selon un seul axe du robot, il faut entre 19,05 et 19,20 mm. Pour dégager le Henge du carter S3, il faut entre 17,71 et 17,80 mm. Ces mesures concernent chaque paire prise isolément. [Relevé des chevauchements en millimètres, par pièce et par phase](collisions-8mm.md)

Le pied mesure 155 × 155 mm. Le modèle replié mesure 233,61 mm de haut et 200,69 mm de profondeur avec les antennes. La tête porte sur quatre zones pendant les 120 relevés à une seconde d’intervalle, servos coupés. L’écart final au neutre atteint 0,058 mm et 0,111°. Les obstacles électroniques sont contrôlés sur la trajectoire, mais ne s’opposent pas au mouvement dans le solveur. Les chemins de câbles au-delà des départs de fiches et les dimensions réelles des cosses du haut-parleur restent à qualifier. [Résultats des simulations, positions et mesures](mesures-implantation-8mm.json)

## Corps à +7 mm, déplacement conjoint du Pi 4, du MakerMind et du Henge

L’essai conserve les six biellettes Pollen, les MG90S et le pied de 155 × 155 mm. Le centre de la Servo 2040 garde ses coordonnées horizontales. Le Pi comprend ses connecteurs et ses départs USB et GPIO. Le gabarit du MakerMind mesure Ø50 × 23,8 mm et se déplace avec sa bague à trois oreilles. Les départs de fils du Henge suivent son boîtier. Les longueurs libres de câble, les cosses réelles du MakerMind et les nouvelles fixations du trio restent à qualifier.

Dans l’essai qui privilégie le passage des six tiges, la Servo centrale est inclinée de 3°. Les minima ci-dessous portent sur les six tiges ensemble, en millimètres. Les valeurs sont arrondies vers le bas. La mesure est plafonnée à 10 mm.

| Équipement | Descente | Dodo posé | Réveil | Interférences restantes dans cette implantation |
|---|---:|---:|---:|---|
| Pi 4 équipé | ≥ 10 | ≥ 10 | ≥ 10 | Roulement 6012ZZ et plateau tournant en collision. Jeu de 0,14 mm avec la Servo équipée. |
| MakerMind avec sa bague | 6,50 | 6,50 | 6,50 | Adaptateurs et fixations des branches S3 et S4. |
| Henge avec ses départs de fil | 5,20 | 7,62 | 7,67 | Carter moteur et adaptateur des branches S1 et S2. |

**Essai final à 12° autour de Y.** La recherche réserve également le roulement et le plateau, puis impose le jeu avec la Servo équipée sur les solides. Le Pi, le MakerMind, le Henge et la Servo gardent au moins 4 mm deux à deux. Le Pi garde 7,08 mm avec le plateau. Le Henge garde 7,16 mm avec le plateau et 8,44 mm avec le roulement.

| Équipement | Jeu minimal avec les six tiges à la descente | Au repos | Au réveil | Collision indépendante des tiges |
|---|---:|---:|---:|---|
| Pi 4 équipé | 5,39 mm | ≥ 10 mm | 6,79 mm | Carters des MG90S S5/S6, coque et fil du DHT22 |
| MakerMind et bague | 7,41 mm | 7,48 mm | 7,49 mm | Adaptateurs S3/S4 |
| Henge équipé | 5,64 mm | 8,53 mm | 8,55 mm | Carters des MG90S S1/S2 |
| Servo 2040 équipée | 7,26 mm | 7,26 mm | 7,26 mm | Aucune détectée à moins de 3 mm |

Un autre placement à 3° dégage le haut-parleur et sa bague de tous les obstacles contrôlés, avec au moins 4,48 mm aux tiges. Dans cette même disposition, le Pi rencontre le roulement et le plateau et le Henge rencontre la tige nº 2 pendant les déplacements. La recherche a donc dégagé le haut-parleur individuellement et les six tiges collectivement, sans obtenir les 3 mm sur le robot complet.

Les quatre implantations ont fait l’objet d’un cycle complet dans MuJoCo. La tête porte sur quatre zones pendant les 120 relevés à une seconde d’intervalle, couple coupé. Hauteur au repos de 232,61 mm, profondeur de 200,69 mm avec les antennes entières et largeur de 155,00 mm. Écart de retour au neutre de 0,058 mm et 0,111°. Les équipements sont des gabarits sans contact dans le solveur. Le contrôle séparé des intersections sur ces mouvements exclut les quatre implantations pour la fabrication. [Positions, jeux et intersections par phase pour les quatre essais](mesures-implantation-7mm.json)

## Corps à +6 mm, Servo 2040 centrale inclinée, six biellettes Pollen

Les deux implantations dégagent les obstacles ciblés. Aucune des implantations essayées ne conserve 3 mm sur l’ensemble du montage. Les valeurs du tableau sont les bornes inférieures du jeu sur la descente, le repos et le réveil, arrondies vers le bas. Le contrôle des obstacles ciblés est plafonné à 10 mm.

| Éléments contrôlés, fiches et départs de fils compris | Servo inclinée de 3° autour de X | Servo inclinée de 12° autour de Y |
|---|---:|---:|
| Pi et branche S3, fixations et rotules comprises | 8,40 mm (tige) | 3,23 mm (vis M3) |
| Pi et branche S4, fixations et rotules comprises | 4,01 mm (tige nº 4, à la descente) | ≥ 10 mm |
| Henge et roulement 6012ZZ | ≥ 10 mm | ≥ 10 mm |
| Henge et plateau tournant | ≥ 10 mm | ≥ 10 mm |
| Pi, Servo 2040 et Henge, deux à deux | ≥ 4 mm | ≥ 4 mm |

À 3°, le Pi empiète sur le volume du haut-parleur, du fil du DHT22 et des tiges nº 1, 2, 5 et 6 au repos. Le Henge rencontre le support de haut-parleur et les branches S1 à S3. À 12°, le Pi rencontre encore le haut-parleur et la branche S1. Le Henge touche S1 et S2 au repos et rencontre également S3 au réveil. Ces interférences concernent des pièces nécessaires aux deux montages, même sans les capteurs optionnels.

Pour chaque implantation, le modèle conserve le pied de 155 × 155 mm. L’encombrement total en dodo est de 155,00 mm de large, 200,69 mm de profondeur et 231,61 mm de haut avec les antennes entières. Couple coupé, les quatre zones d’appui portent sur 120 relevés consécutifs à une seconde d’intervalle. La levée initiale est de 12,13 mm avec une dérive latérale inférieure à 0,05 mm. L’écart final au neutre atteint 0,058 mm et 0,111°. Les équipements sont des gabarits contrôlés géométriquement pendant le mouvement. Le simulateur permet leur interpénétration, ce qui explique que le cycle puisse se terminer malgré ces collisions.

La recherche a évalué 344 placements du Pi et 194 du Henge à 3°, puis 64 et 32 à 12°, affinements compris. Elle inclut les connecteurs et les premiers tronçons de câble. Le parcours complet de nouveaux fils et les supports de fabrication restent à définir si une implantation franchit ce premier contrôle. [Mesures par phase, positions et association des six rotules](mesures-inclinaison-6mm.json)

## Servo 2040 inclinée au centre et Henge abaissé, corps à +5 mm

L’essai dégage la Servo 2040 équipée, fiches et premiers tronçons de câbles compris. La carte pivote de 3° autour de son centre puis descend de 3 mm. Son centre conserve ses coordonnées horizontales. Le centre du Henge descend à 29,96 mm du sol. Le Pi, la Servo et le Henge gardent au moins 4 mm deux à deux dans cette disposition (mesure plafonnée à 4 mm).

| Éléments contrôlés sur le modèle de cette disposition | Dodo | Réveil |
|---|---:|---:|
| Henge équipé ↔ roulement et plateau | Collision | Collision |
| Henge équipé ↔ tige de la biellette nº 6 | 0,52 mm | 0,65 mm |
| Pi équipé ↔ carters S3/S4 et tige de la biellette nº 4 | Collision | Collision |
| Servo 2040 équipée ↔ mécanisme et coque | ≥ 3 mm | ≥ 3 mm |

La simulation rejoue les six biellettes. La tête garde quatre zones d’appui sur les 120 relevés, couple coupé. Hauteur en dodo 230,61 mm. Erreur de retour au neutre 0,058 mm et 0,111°. Les gabarits électroniques sont contrôlés géométriquement à partir de ces poses. Le solveur de mouvement laisse les équipements en collision se traverser. Cette disposition est écartée pour le montage réel.

La recherche a croisé 120 inclinaisons et directions de la Servo, 64 placements du Pi et 39 placements bas du Henge. Parmi ces 299 520 combinaisons, 1 982 dégagent les trois équipements entre eux au seuil de 3,03 mm. Le contrôle final inclut le roulement, le plateau équipé, les porte-fusibles, les coques et les six branches. Des essais complémentaires ont ajusté les trois pièces à la fois, puis cherché le Pi dans le volume laissé par la Servo et le Henge et inversement. Aucun montage essayé n’atteint 3 mm partout. Les supports démontables à redessiner et les longueurs de fil au-delà des premiers tronçons restent hors de cette étude. [Mesures du modèle et des essais complémentaires](mesures-inclinaison.json)

## Pi réorienté, fiches coudées et Servo 2040 centrée

L’essai complémentaire porte sur +5 et +6 mm. Pour chaque hauteur, huit configurations du Pi couvrent les départs USB latéraux, vers le haut et vers le bas et les deux sens d’une fiche USB-C coudée. La géométrie de cette fiche reprend le gabarit Goobay connu du projet. Les prises USB-A conservent leur sens d’insertion. Le Henge possède deux configurations de sortie des fils. Les coudes simulés ont un rayon de 10 mm à l’axe (8 mm côté GPIO). Ces cotes constituent des hypothèses de montage.

La recherche affine seize positions par configuration sur une grille de 2 mm. Elle compare ensuite les maillages et sélectionne une paire Pi/Henge pour rejouer les contrôles de distance à la descente, au repos et au réveil. Un essai avec le Pi dépourvu de fiches externes isole l’effet du volume de la carte. Un autre vérifie le retournement de la fiche coudée de la Servo 2040 en gardant son circuit à la même place. Le tableau de ce rapport et les fichiers de mesures emploient des millimètres.

| Rehausse totale | Hauteur en dodo | Pi équipé au réveil | Henge équipé au réveil |
|---|---:|---|---|
| +5 mm | 230,61 mm | Contact avec la Servo 2040 et la biellette nº 2 | 0,11 mm avec la coque avant de la tête |
| +6 mm | 231,61 mm | Contact avec la Servo 2040 et les départs USB/JR ; 0,30 mm avec la biellette nº 6 | Contact avec la coque avant de la tête |

Ces valeurs correspondent à la paire sélectionnée à chaque hauteur. Les deux recherches (128 positions affinées du Pi et 32 du Henge par hauteur) échouent au seuil de 3 mm. Même en enlevant les fiches externes du Pi, le meilleur essai de carte seule à +6 mm laisse 0,50 mm avec la Servo 2040. Retourner la fiche côté Servo laisse 1,54 mm avec la biellette nº 1 au réveil. Les supports démontables et les trajets distants des fils étaient libres de modification ; ces interférences suffisent déjà à écarter les implantations étudiées.

Sur les deux cycles simulés, la tête garde ses quatre zones de contact pendant les 120 relevés à une seconde d’intervalle, couple coupé. Le retour au neutre atteint 0,058 mm et 0,111°. Les obstacles électroniques sont contrôlés géométriquement sur le mouvement enregistré. Les [mesures du cycle et des câbles](mesures-fiches.json) donnent les valeurs par phase.

## Premier essai à +3 et +5 mm


Avec la Servo 2040 au centre, aucune des implantations essayées pour le Pi 4 et le Henge ne conserve 3 mm de jeu dans le pied de 155 × 155 mm. La rehausse minimale compatible avec toute l’électronique reste à déterminer. L’essai antérieur à +33 mm dimensionnait un étage dédié avec deux parois de 2 mm.

| Rehausse du corps | Hauteur totale en dodo | Contact tête sur corps sans couple | Erreur de retour au neutre | Implantation des cartes |
|---|---:|---|---|---|
| +3 mm | 228,61 mm | 4 zones sur 120 relevés en 120 s | 0,058 mm et 0,111° | L’enveloppe du Pi équipé touche le départ USB de la Servo 2040 et l’adaptateur S6. |
| +5 mm | 230,61 mm | 4 zones sur 120 relevés en 120 s | 0,058 mm et 0,111° | L’enveloppe du Pi équipé touche les départs USB et JR. Le Henge équipé passe à 0,28 mm du MG90S S2. |

Les profondeurs en dodo atteignent 200,69 mm avec les antennes entières. Les deux simulations MuJoCo conservent les six branches Pollen et déplacent le corps et son mécanisme verticalement par rapport au pied. Les gabarits électroniques sont contrôlés séparément. Le cycle mécanique seul peut réussir malgré une collision du câblage.

La recherche place le Pi et le Henge indépendamment, avec prises branchées et premiers millimètres des fils. Elle teste différentes orientations et positions avec une grille de 2 mm, puis compare les maillages à plusieurs positions de descente et de réveil. Les anciens supports démontables peuvent être redessinés. Une seconde recherche accorde aux pièces le volume d’un pied circulaire de diamètre 155 mm et remonte aussi le roulement. Parmi les placements explorés, cette variante présente également des collisions. Les chemins de câbles complets et les supports restent à concevoir pour une implantation viable.

Les mesures des meilleurs compromis explorés et des deux cycles figurent dans [mesures.json](mesures.json). Les distances sont en millimètres. Dans `ecarts`, la première valeur est le jeu et la seconde le volume de recouvrement en mm³. Le calcul du jeu entre appareils est plafonné à 6 mm.
