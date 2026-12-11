# Supports ouverts des MG90S d’antenne

Montage AliExpress K, jupe raccourcie de 1,25 mm. Remplacer les deux supports d’antenne communs par les pièces gauche et droite du dossier `coque-prototype`. Présenter le cordon par le côté ouvert avant de visser les oreilles du MG90S. Suivre son trajet dans l’Atelier avec JR15 ou JR17 isolé.

| Jeu minimal calculé | Gauche JR15 | Droite JR17 |
|---|---:|---:|
| Cordon – nappe reSpeaker | 3,20 mm | 3,23 mm |
| Cordon – carte XIAO | 1,82 mm | 3,02 mm |
| Support imprimé – nappe reSpeaker | 3,09 mm | 3,09 mm |
| Cordon – bord du passage imprimé | 0,75 mm | 0,75 mm |

La cote de sortie de 4,5 à 6 mm se mesure depuis le fond du boîtier du MG90S. La simulation suppose une sortie centrée sur la face courte, un cordon plat de 2,05 × 7,25 mm et un premier virage possible dès la sortie. Les données JR15 et JR17 contiennent les sections, leur déplacement par millimètre de variation et la ligne centrale en millimètres au neutre. L’enveloppe convexe de chaque tronçon aux deux extrêmes couvre aussi les cotes intermédiaires.

Le contrôle géométrique porte sur les quatre plots de vis et les zones de liaison à la coque. Chaque STL réimporté forme un seul solide fermé. Le test de continuité conserve pour chaque plot un chemin de matière jusqu’à la coque après une érosion numérique de 1 mm sur une grille de 0,2 mm. La tenue au serrage et l’effet du jeu de montage sur la position du fil restent à essayer avec le PLA et les servos réels.

Entre la reprise du cou et le passage ouvert du support droit, faire contourner à JR17 le bord de la XIAO. Prévoir 121,0 mm de cordon dans la tête, soit 23,3 mm de plus que pour le trajet direct. Le minimum calculé passe de 1,40 à 3,02 mm côté XIAO. Le trajet conserve 3,23 mm côté nappe, 1,96 mm côté coque arrière et 1,53 mm entre JR15 et JR17. Le montage réel devra maintenir cette courbe sans tendre le cordon pendant le mouvement du cou.

Exécuter `dessiner.py` pour reconstruire les STL et leur contrôle. Exécuter ensuite `packaging/exporter_cordons_connecteurs.py` depuis la racine pour mettre à jour le kit et la scène, puis `verifier_passages.py` avec les poses K. Les 5 581 poses couvrent la descente, le repos, le réveil, le oui, le non, la curiosité et la séquence des 20 émotions. Le contrôle des obstacles mobiles s’arrête à 8 mm. La forme du câble dans la tête est solidaire de son support dans cette simulation.
