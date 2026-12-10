# Rejouer le prototype à chapes AliExpress K

Utiliser l’environnement des études MuJoCo avec NumPy, SciPy, manifold3d et python-fcl. Les scripts s’exécutent depuis la racine du dépôt avec le dossier `fixations` comme chemin d’accès au script. Commencer par produire les ressources de [l’empilage de référence](README.md) et les fichiers de l’étude précédente avec `analyse_chapes_k.py 2`.

| Script | Arguments |
|---|---|
| `montage_chapes_reglables.py` | `0 1.65 --recul-bras 3.2` |
| `degagement_jupe_chapes_k.py` | `chapes-reglables-bas-0-haut-1.65-bras-3.2` |
| `cou_chapes_k.py` | `chapes-reglables-bas-0-haut-1.65-bras-3.2 --incliner` |
| `temoin_chapes_k.py` | `chapes-reglables-bas-0-haut-1.65-bras-3.2` |
| `controle_final_chapes_k.py` | `chapes-reglables-bas-0-haut-1.65-bras-3.2 --incline --largeur-bille 6 --cale 0.4` |

Les scripts suivants utilisent l’identifiant du contrôle `controle-cou-incline-chapes-reglables-bas-0-haut-1.65-bras-3.2-bille-6-cale-0.4`.

1. Lancer `mesures_chapes_k.py` avec cet identifiant pour mesurer les paires critiques au-delà du seuil de tri.
2. Lancer `contact_dodo_chapes_k.py` avec le nom du montage puis l’identifiant pour mesurer la distance entre les contacts porteurs et les zones retouchées.
3. Lancer `faisceau_chapes_k.py` avec l’identifiant et `--longueur 167 --azimut 140 --elevation -16 --forme 0.352 0.801 0.791` pour contrôler le toron sur toutes les poses.
4. Lancer `export_chapes_k.py` pour regrouper les STL, les mesures et la notice. L’export vérifie les dix séries de poses, les jeux, les quatre contacts au repos et l’intégrité du ZIP. Il conserve explicitement l’alerte sur les vis qui traversent l’enveloppe pleine de leur propre chape.

Les six centres de bille inférieurs sont conservés. Le calage angulaire initial des bras est recalculé pour retrouver les six longueurs de 85 mm. La tête du modèle dépend cinématiquement de la branche S6. Son repère est conservé pendant le déplacement du septième pivot passif. Les bras, chapes et volumes de visserie sont contrôlés après intégration du mouvement. Le simulateur de référence emploie des inerties imposées et des maillages de contact simplifiés pour le repos.
