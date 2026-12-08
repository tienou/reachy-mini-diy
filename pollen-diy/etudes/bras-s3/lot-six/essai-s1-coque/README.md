# Adaptateur S1 et poche intérieure de la coque

**Essai du 8 décembre 2026. Montage rejeté pour l'impression et l'achat des six biellettes Pollen.** La carte conserve la position abaissée de l'étude précédente, avec ses neuf fiches JR. Deux contacts persistent indépendamment de la forme de la partie centrale de l'adaptateur.

| Éléments | Résultat dans le modèle |
|---|---|
| Circuit nu de la Servo 2040 et carter fixe du MG90S S1 | Interpénétration de 0,77 mm³ |
| Circuit et fixations M2 du palonnier S1 | Contact à la descente et au réveil |
| Circuit et siège de la rotule à 40 mm | Contact à la descente et au réveil |
| Circuit et coque | La poche ramène l'intersection de 27,89 à 18,80 mm³ |
| Sortie des fils du bornier EXT | Son enveloppe dépasse de 3,60 mm un plan tangent extérieur à la coque d'origine |

Le [bras S1 d'essai](adaptateur-S1-40mm.stl) est d'un seul tenant. Les deux centres restent distants de 40 mm. La recherche a évalué 3 969 profils sur grille, puis sept profils avec les solides du modèle. Un deuxième essai enlève aux sept pièces le volume balayé par le circuit avec une réserve de jeu. Même après rétablissement du moyeu et du siège, chaque pièce évidée se décompose en au moins deux solides. Cet essai d'évidement utilise une enveloppe conservatrice. Le contrôle distinct sur les fixations M2 utilise le circuit percé de 1,6 mm à sa taille nominale. [Profils](profils.json) · [Évidements et quincaillerie](evidement.json)

La [coque d'essai](coque-poche-interieure.stl) comporte une poche borgne de 472 mm³. Le calcul protège les faces extérieures et le bord dans la zone usinée avec une réserve de 1,65 mm. Les fiches JR disposent de 8,95 mm côté coque. La fiche USB coudée a 1,24 mm. Les positions des connecteurs et des fils correspondent aux gabarits de l'étude. [Mesures de la coque](coque.json)

## Dodo et réveil

La scène charge les deux STL d'essai et les six biellettes. Le calcul tient compte de la nouvelle inertie du bras S1. La tête reste en contact avec le corps sur quatre zones pendant les 120 relevés à une seconde d'intervalle, couple coupé. La poche est à plus de 5,95 mm des points d'appui échantillonnés. L'emprise au repos est de 155,00 mm en largeur et 200,69 mm en profondeur. Au réveil, le modèle revient à 0,058 mm et 0,111° du neutre. Un contrôle géométrique distinct sur les poses montre que cette trajectoire traverse la carte. Le retour au neutre en simulation ne valide donc pas le mouvement du robot assemblé. [Cycle MuJoCo](cycle.json) · [Mesures de S1 par phase](jeux-S1.json)

Sur l'ensemble du cycle, les bornes inférieures conservatrices restent au-dessus de 3,09 mm pour le fil DHT22 côté mécanisme, de 3,86 mm entre le MakerMind avec sa bague et les biellettes 1 et 6, de 3,86 mm entre carte équipée et S2 et de 4,12 mm entre carte équipée et tête. Elles sont transférées du cycle précédent en retranchant le déplacement maximal des pièces. Le bras S1 modifié est contrôlé séparément. [Jeux conservés](jeux-conserves.json)

Pour reproduire l'essai avec la scène de l'étude précédente dans `build/six-pollen/carte-abaissee`, lancer [profil_s1.py](../../profil_s1.py) successivement avec les arguments `coque`, `grille`, `choisir`, `evaluer`, `cycle`, `mesurer`, `jeux`, puis `evider`.
