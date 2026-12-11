# Jupe raccourcie de 1,25 mm · biellettes AliExpress

Le gain de 1,25 mm est conservé. La jupe d’essai regroupe les quatre supports du Pi 4, les quatre supports de la Servo 2040 et les trois supports du haut-parleur. Les onze ancrages rejoignent la paroi. Le STL réimporté forme un seul solide fermé. Un contrôle axial de rayon 0,72 mm sur 2,83 mm dans chacun des onze avant-trous ne rencontre aucune matière. La résistance des fixations reste à confirmer sur pièce imprimée.

## Entrées de la Servo 2040

Le contrôle porte sur les 32 premiers millimètres des neuf cordons JR et de l’USB, avec leurs fiches en place. Les courbes de sortie de JR15, JR17 et de l’USB tiennent compte de la course des bras. Le calcul utilise un cordon JR plat de 2,00 × 7,20 mm et un câble USB de diamètre 5,35 mm. L’épaisseur du cordon JR du montage réel reste à mesurer.

| Paire contrôlée | Jeu minimal simulé |
|---|---:|
| JR17 et biellette S6, pendant la descente | 3,63 mm |
| USB et bras S4 | 3,23 mm |
| USB et fil DHT22 | 3,27 mm |
| Deux cordons JR distincts | 3,03 mm |
| JR1 et haut-parleur | 3,36 mm |
| Jupe imprimable et mécanisme mobile | 3,40 mm |
| Faisceau du cou et paroi | 3,92 mm |
| Cordon JR et boîtier de la fiche JR voisine, à la sortie | **2,70 mm** |

La mesure à la sortie exclut le contact prévu avec la propre fiche du cordon. Elle inclut le plastique de la fiche voisine. L’entraxe des voies occupées est de 5,08 mm. Changer la courbe après la sortie ne résout pas ce point. À trajectoire identique, le jeu calculé atteint 3,055 mm pour une épaisseur de cordon de 1,30 mm, 3,005 mm à 1,40 mm et 2,955 mm à 1,50 mm. Ces valeurs nominales n’incluent pas la dispersion des fiches et des sertissages. Pour choisir la suite, mesurer au pied à coulisse la plus forte épaisseur des fils isolés à la sortie des fiches, dans le sens perpendiculaire au plat du cordon, sans les comprimer.

## Dodo, réveil et émotions

Le contrôle couvre 5 581 poses, dont les 20 émotions et le hochement « oui ». En dodo, la simulation conserve quatre zones de contact pendant 120 secondes avec le couple des servos coupé. Au retour au neutre, l’écart simulé est de 0,071 mm et 0,119°. Les mesures de course concernent les pièces mobiles. Dans l’assemblage fixe, certains carters MG90S sont plus proches de la paroi, dont S4 à 1,13 mm.

Le jeu nominal de 2,70 mm entre le cordon JR et la fiche fixe voisine est accepté pour cette révision. La consigne de 3 mm avec les pièces mobiles est conservée. Le ZIP distribue la jupe raccourcie et sa bague inférieure de haut-parleur dans le [kit AliExpress K](../../../impression-mm/biellettes-aliexpress/prototype-chapes-K/).

[STL d’étude](jupe-supports-K-125.stl) · [Résultats détaillés](controle-jupe-cordons-125.json)
