# Empilage avec le Henge dans le pied

**[Biellettes Pollen sur MG90S — montage non fonctionnel](../../BIELLETTES-POLLEN-NON-FONCTIONNEL.md).** La jupe et ses trois supports électroniques sont des pièces communes aux deux variantes.

| Fichier du ZIP | Quantité | Utilisation |
| --- | ---: | --- |
| `Pied-rehausse-21mm.stl` | 1 | Pied fixe noir galbé avec une rehausse de 21 mm. Il accueille le Henge sous le roulement. La coque colorée tourne au-dessus. |
| `Support-rotation-etude.stl` | 1 | Support associé au mécanisme de rotation de cette étude. |
| `Bride-cartouche-PD-pied.stl` | 1 | Bride de la prise d’alimentation du pied rehaussé. |
| `Plateau-guides-lacet.stl` | 1 | Plateau fixe qui guide le JR du servo de rotation et les deux fils d’alimentation. |
| `Jupe-supports-Pi-Servo-HP.stl` | 1 | Fixation du Raspberry Pi 4, de la Servo 2040 et du haut-parleur horizontal. |
| `Bride-HP-imprimer-3.stl` | 3 | Montage antérieur à brides. Omettre ces trois brides pour le montage AliExpress K à bague collée. |

Les fichiers sont en millimètres. Les deux montages utilisent le Henge et le MG90S de rotation dans le pied, puis le Pi 4, la Servo 2040 et le haut-parleur horizontal. Les pièces ci-dessus sont communs. Dans l’Atelier, ouvrez **Réglages → Câbles en vue 3D → Guide JR du plateau** pour observer la boucle pendant la rotation.

Prévoir environ **174 mm de JR libre entre les deux reprises**. Le rayon minimal modélisé atteint 6,55 mm dans le guide et 5,09 mm dans la boucle. Sur le robot, faire tourner le corps à la main jusqu’aux deux butées avant de serrer les colliers. [Étude mécanique et STL sources](https://github.com/tienou/reachy-mini-diy/tree/v0.1.0-beta.34/pollen-diy/etudes/henge-sous-roulement/rotation-dans-alesage/flanc-moteur/fixations)


## Contrôles de la bêta 34

Les deux cycles simulent neuf MG90S, un entraxe de bras de 40 mm et six biellettes de 85 mm. La série AliExpress conserve les inerties de référence. Elle utilise deux enveloppes cylindriques de Ø10 × 15 mm par biellette, centrées à 5 mm de leur extrémité, et une tige M3. Les marges sont calculées sur les poses enregistrées en descente, au repos et au réveil. Les colonnes « poses » et « obstacles » des rapports précisent la couverture. Une paire absente de la liste des passages sous 3 mm a franchi ce seuil sur les poses de l’étude.

- [Pollen avec les six bras communs](controle-pollen.json). Le minimum bras–biellette atteint 1,481 mm sur S4 à la descente et 1,504 mm au réveil. Le dodo garde quatre contacts pendant 120 s sans couple. Au réveil, le retour au neutre atteint 0,063 mm et 0,113°. Conserver le montage spécifique de la vis et de l’entretoise sur S3.
- [AliExpress avec les mêmes bras](controle-aliexpress.json). L’enveloppe des chapes rencontre les bras sur S1, S2, S4, S5 et S6. Les fixations électroniques restent communes.
- [Essai unitaire AliExpress avec un recul de 2 mm](../../biellettes-aliexpress/essai-2mm/). Contrôler une vraie chape avant toute série.

La vue générale de l’Atelier permet de comparer les rotules. Les chiffres ci-dessus proviennent de la scène mécanique dédiée à l’empilage. Les vis, entretoises, débattements réels des chapes K et le comportement sous charge nécessitent une vérification sur établi.
