# Bras S1 droit pour la coque rehaussée de 28 mm

> **[Biellettes Pollen sur MG90S — montage non fonctionnel](../../../BIELLETTES-POLLEN-NON-FONCTIONNEL.md).** Les pièces spécifiques sont réservées à l’étude. Ne pas les commander ni les imprimer pour assembler le robot.

La variante historique utilise un [bras S1 droit](adaptateur-S1-droit-40mm.stl) en millimètres à 100 %. Il remplace le bras coudé S1 de la bêta 30. Les branches S2 à S6 gardent leurs pièces et leur visserie. Le MG90S et la biellette Pollen de 85 mm sont conservés.

![Les deux bras S1 vus de dessus à la même échelle](comparaison-S1.png)

Le bras passe de 23,07 à 8,42 mm de largeur. La distance entre l’axe du servo et celui de la vis de rotule reste de 40 mm. La portée de la rotule est reculée de 1,6 mm suivant l’axe de sa vis. Ce décalage est intégré à la pièce.

1. Poser l’embase plane sur le palonnier double du MG90S. Le modèle prévoit un palonnier de 1,7 mm d’épaisseur et deux fixations M2 à ±5,5 mm. Vérifier ces cotes sur le palonnier livré.
2. Loger un écrou M3 standard de 2,4 mm dans le siège. Passer une vis **fraisée M3 × 14 mm, tête comprise** par la bille. Une vis de cette longueur dépasse de 0,25 mm de l’écrou dans le modèle.
3. Vérifier à blanc que la bille peut pivoter librement, que le palonnier est bien assis et que la vis est freinée après réglage.

La simulation porte sur la descente, 120 secondes en dodo sans couple et le réveil. La distance minimale calculée entre les têtes des vis S1 et S6 est de 3,638 mm en descente et de 3,551 mm au réveil. La même paire donne 2,069 mm au réveil sur la bêta 30. Le minimum du fil DHT22 reste de 3,387 mm. Ces contrôles évaluent les encombrements nominaux. La résistance du bras en PLA et les tolérances des pièces réelles restent à confirmer au montage.

Le bras passe à 3,194 mm de la coque et à 4,327 mm du bras S2. Près de ses propres articulations, les minima sont de 1,050 mm avec sa biellette et de 1,803 mm avec son moteur. Un autre passage rapproché se trouve sous la tête, entre les extrémités hautes des biellettes S1 et S2. Elles gardent 1,97 mm de jeu dans le modèle, y compris au réveil. [Mesures du cycle](mesures.json)
