# Ce que le Reachy Mini de Pollen apporte à notre DIY

Pour le prototype actuel à coque Pollen et MG90S, voir la [revue de la documentation Pollen pour le DIY](documentation-pollen-pour-le-diy.md).

La [fermeture révisée et ses huit STL](fermeture-interieure.md) succèdent à l’essai décrit ci-dessous. Les dimensions de 157,3 mm de large correspondent au premier prototype.

**Décision pour le montage.** Garder les biellettes de 105 mm et travailler sur les attaches hautes. Dans MuJoCo, notre tête descend sur le corps lisse de Varshil, les deux barres blanches disparaissent et quatre zones portent encore la tête deux minutes après la coupure des neuf servos. Le premier montage occupe **155,0 × 157,3 × 289,3 mm** au repos. Deux interférences dans le cou et un dépassement latéral de 2,3 mm empêchent de le proposer à l’impression.

![En haut, le robot de Pollen éveillé puis endormi. En bas, le DIY actuel puis notre essai sans piliers, sous le même angle.](dodo-pollen-diy.png)

## Ce que montre réellement le dodo de Pollen

Dans la vidéo fournie, la tête disparaît en partie derrière la lèvre avant du corps. Le programme permet de comprendre le mouvement. Le daemon suspend le suivi et les petits mouvements liés à la parole, ramène la tête vers son neutre si nécessaire, commande une descente de deux secondes, attend la stabilisation puis désactive les moteurs. Sa cible vaut environ **21 mm vers l’arrière, 1 mm sur le côté, 44 mm vers le bas et 24,4° de tangage**, dans le repère du SDK. Une fois la tête posée, la caméra de l’œil peut filmer l’intérieur sombre de la coque. [Séquence de sommeil][daemon] · [Diagnostic caméra][trouble]

Le modèle officiel distingue les coques visibles et les volumes simplifiés qui calculent les contacts. Nous avons rejoué les angles officiels, laissé agir la pesanteur, puis mesuré les forces de contact avec les moteurs désactivés. Deux régions avant et deux arrière portent la tête. Cela établit le principe du couvercle dans **le modèle numérique**. Une région peut contenir plusieurs points de contact. Le test ne permet pas de déduire la présence de quatre patins ou capteurs sur le produit vendu. [Scène et maillages Pollen][mjcf]

## Premier essai dans le corps de Varshil

Le centre de tête au neutre DIY est à 172,1 mm. Le centre au repos du modèle Pollen est à 128,8 mm dans le repère de la scène. Nous avons enregistré **la transformation obtenue après la coupure**, avec son orientation réelle, pour l'appliquer à la tête DIY. La consigne SDK et la pose de repos mesurée diffèrent sous l’effet de la pesanteur, des contacts et des repères.

| Variante numérique | Résultat pour les six biellettes de 105 mm | Conséquence pour le montage |
|---|---|---|
| Platines actuelles | Les six axes échouent à la pose finale avec les limites du pilote actuel. | Enlever les piliers seuls supprimerait les appuis du dodo actuel. |
| Platine basse déplacée de 7 mm vers l’avant et de 18 mm vers le bas | Les 51 poses de la trajectoire sont accessibles. | La platine et les moteurs occupent ensemble 4 184 mm³ du support de roulement. Il faudrait refaire cette liaison dans le pied. |
| Attaches hautes déplacées de 13 mm vers l’arrière et de 14 mm vers le haut | Les 51 poses sont accessibles. Avec la coque lisse et les volumes de contact de Pollen, les quatre zones restent chargées une fois les neuf moteurs coupés. | Le pied reste à sa place. Il faut reprendre l’intérieur de la coque arrière et dégager le Henge. |

Pour chaque famille, le calcul a essayé **5 329 décalages** en X et Z, de −36 à +36 mm au pas de 1 mm, sur la branche cinématique du pilote. Il en reste 1 131 pour les pivots bas et 994 pour les attaches hautes, avant contrôle des volumes. Les décalages du tableau sont les plus courts de cette grille. L’essai utilise le centre de tête comme repère commun et les bornes articulaires du DIY. Il conserve les coques extérieures et le montage de la caméra dans l’œil. [Calcul de portée et comparaison](../simulation/comparer-dodo-pollen.py) · [Maquette articulée](../simulation/essai_fermeture.py)

| Mesure en dodo | DIY actuel | Essai sur la coque |
|---|---:|---:|
| Longueur × largeur, tout compris | 155,0 × 155,0 mm | 155,0 × 157,3 mm |
| Hauteur totale, antennes comprises | 322,4 mm | 289,3 mm |
| Hauteur du centre de tête | 171,2 mm | 129,0 mm |
| Appui observé avec neuf servos coupés | Quatre bossages sur leurs sièges | Quatre régions de la lèvre avant/arrière |

**Ce qu’il reste à corriger pour imprimer.** Dans la variante haute, le cou déplacé recoupe environ **501 mm³** de la pièce arrière et **2 107 mm³** du gabarit du Henge en pose cible. Le même contrôle trouve zéro intersection avec les solides de la caméra OV4689, de son support et des deux servos d’antenne à l’intérieur de la tête. La coque et des éléments d’antenne sortent de l’aplomb sur un côté. Changer simplement la position latérale demandée de quelques millimètres n’a pas suffi à centrer le repos passif. [Contrôle volumique reproductible](../simulation/controle_fermeture.py)

**Prochain prototype mécanique.** Garder le pied, le roulement et le Pi 4 à leur hauteur actuelle. Reprendre le support haut et ses fixations côté intérieur, prévoir un centrage passif sur la lèvre, puis déplacer le Henge avec sa selle et ses colliers. Les critères avant impression sont 155 × 155 mm au repos, quatre portées stables sans couple, au moins 3 mm entre faisceau et collier sur le trajet, et des antennes qui se replient puis se relèvent sans croiser la nappe. L’essai utilise les inerties du modèle DIY et les volumes de contact simplifiés de Pollen. La masse de la future fixation, les tolérances du PLA, le jeu des rotules, le retour au réveil de cette variante et toute l’enveloppe des câbles restent à qualifier. Les forces disponibles dans MuJoCo ne sont pas mesurées par les MG90S.

## Revue du dépôt complet

Révision étudiée **77e6fbcb2c7e7486698359ff9f907721aee5cb08**, 966 chemins suivis. L’inventaire couvre toute l’arborescence. L’inspection détaillée et les exécutions portent sur les composants utiles au DIY. Les tests de Pollen sur robot physique et les services en ligne n’ont pas été exécutés. [Arbre de référence][arbre]

| Domaine | Ce qui peut servir au projet | Application au DIY |
|---|---|---|
| Descriptions MJCF, URDF, maillages visuels et de contact | Partager la même silhouette et distinguer rendu, cinématique et appuis. | Les contacts de coque servent dans l’essai. Conserver les rotules, les 105 mm et les limites MG90S dans le moteur du DIY. [Descriptions][desc] |
| Cinématique et commande | Pollen propose un moteur analytique avec liaisons Rust et un moteur Placo. Le SDK sépare déplacement interpolé et pointage continu. | Python et MuJoCo conviennent déjà aux gestes de l’Atelier. Valider chaque trajectoire dans notre géométrie avant de comparer des performances ou de porter le solveur. [Cinématique][kin] · [Philosophie des mouvements][motion-guide] |
| Daemon et backends réel, MuJoCo, maquette | Le même vocabulaire de gestes sert pour plusieurs backends. Le cycle de sommeil interrompt les sources de pointage. | L’Atelier recentre désormais les axes avant un dodo demandé en plein regard ou geste éloigné. Garder la coupure conditionnée aux quatre appuis dans le simulateur. [Backends][back] |
| SDK Python, protocoles et serveur | Commandes de haut niveau, état observable, tâches longues et verrou des applications gérées. Ce verrou ne couvre pas tous les clients SDK directs. | Conserver une seule boucle propriétaire des MG90S. Webcam, micro, MCP et futur Home Assistant lui soumettent des intentions. Exposer l’état et la fin effective d’un geste. [Protocoles][io] · [Verrou des applications][lock] |
| Vision, suivi et calibration | Détection YuNet, visée à partir d’un pixel et calibration de la caméra. | La webcam du PC est fixe. Avec l’OV4689 dans l’œil, transformer le rayon du pixel avec la pose de tête et calibrer l’objectif à sa résolution d’usage. Suspendre les observations pour le mouvement en dodo. [Suivi][vision] · [Calibration][calib] |
| reSpeaker et orientation à la voix | L’exemple lit un angle et un indicateur de parole, puis transforme la direction mesurée sur la tête vers le repère du robot. | C’est la meilleure reprise pour ta Flex Circular-4. Tester gauche, face, droite et arrière avec la tête immobile puis tournée. Confirmer le repère et les commandes disponibles sur le firmware Flex/XIAO. Utiliser le réveil vocal local séparément. [Exemple de direction sonore][doa] · [Pilote de l’antenne micro][dsp] |
| Son, caméra et téléprésence | Le serveur média partage les périphériques et distribue ses flux. GStreamer et le client WebRTC sont déjà intégrés dans la pile Pollen. Pollen fournit aussi un outil d’égalisation du haut-parleur. | Garder Pi 4, Flex et haut-parleur 5 W sur le robot. Essayer une liaison LAN vers le Xeon, ou une session cloud à la demande. Mesurer délai de réponse, écho en lecture et charge CPU avant de choisir entre cette pile et Kyber. Étalonner le 5 W dans notre propre coque. [Serveur média][media] · [Outils de calibration][tools] |
| Gestes enregistrés, expressions, sons | Les enregistrements associent pose, durée et éventuellement une piste audio. Les bibliothèques d’émotions sont distribuées séparément. | Le DIY contient déjà 20 expressions adaptées. Garder les clips et leurs crédits, ajouter en priorité les transitions écoute → réflexion → réponse avec un retour propre au neutre. Rejouer chaque geste après modification mécanique. [Lecteur d’enregistrements][moves] · [Crédits DIY](../NOTICE) |
| Applications Python, hôte TypeScript, applications distantes | Modèles d’apps, gestion de la session, détection de déconnexion et animations TypeScript. | Une app familiale peut demander « regarde », « raconte », « dors ». Le Pi conserve les limites articulaires, les états et le réveil de secours. Cette séparation laisse le choix de l’IA sur Xeon ou cloud. [Applications Python][apps] · [Pile TypeScript][ts] · [Exemple d’intégration IA][ai] |
| Home Assistant | Découverte mDNS, état exposé sur le LAN et intégration HACS séparée, avec des automatisations. | Commencer par « dort », « réveillé » et le service dodo/réveil. L’API actuelle de l’Atelier diffère du daemon attendu par l’intégration. Il faudra un adaptateur. Le rôle d’assistant vocal Home Assistant demande aussi sa chaîne de parole. [Contrat Home Assistant][ha] |
| IMU, NFC et périphériques | Exemple d’IMU et gestion d’activités par tags NFC. Les outils moteur ciblent les servos de l’original. | Utiliser l’accélération pour détecter qu’on soulève le robot après essai sur table. Vérifier quels axes le composant acheté fournit. NFC reste optionnel. Les MG90S PWM exigent leur propre calibration et une alimentation servo commutable pour un vrai arrêt électrique. [Exemple IMU][imu] · [Outils matériels][tools] |
| Tests, documentation, distributions et maintenance | 143 chemins de tests, documentation d’API générée, tests sur robot physique distincts, CI et paquets pour plusieurs OS. | Garder les tests numériques sans webcam ni réseau, les sept langues hors ligne et un essai d’installation par OS. Avant un pilote réel, ajouter un essai sur banc avec les moteurs et le réveil vocal encore actif après coupure de la branche servo. [Tests][tests] · [CI physique][ci] · [Générateur OpenAPI][openapi] |

Les 195 chemins de documentation, 18 chemins d’exemples, 445 sous le code et les ressources Python, 113 sous TypeScript, ainsi que les répertoires de workflows, scripts, guides d’agents et utilitaires de release ont été inclus dans l’inventaire. Les réglages du poste, fichiers de verrouillage et recettes de publication appartiennent à la chaîne de Pollen. Redistribuer une géométrie ou une émotion impose de garder son attribution et ses conditions propres. Le dépôt distingue la licence logicielle Apache-2.0 de celle du dessin matériel. [Licence et README de Pollen][readme] · [Attributions du DIY](../NOTICE)

## Changements disponibles dans cette version de travail

- **Dodo depuis le suivi ou une expression.** Si un axe commandé est à plus de 10° de son neutre, l’Atelier prend 0,8 s pour recentrer les neuf commandes avec une interpolation douce avant de descendre. Une demande de réveil pendant le recentrage repart de la commande courante. Le suivi visuel cesse d’influencer la descente. Ce seuil est propre au simulateur DIY. [Pilotage](../simulation/voix.py) · [Test d’interruption](../simulation/verifier-suivi.py)
- **Contrôle des appuis.** L’état HTTP et le connecteur MCP exposent désormais les quatre charges normales en newtons sous `chargesAppuisN`, dans l’ordre des sièges 0 à 3. Le simulateur compte les sièges au-dessus de 0,02 N. Le test enlève un appui et vérifie que les servos restent actifs. [État Atelier](../simulation/atelier.py) · [Test des appuis](../simulation/verifier-appui.py)
- **Comparaison mécanique hors ligne.** La maquette ci-dessus peut être rejouée à partir du dépôt Pollen déjà téléchargé. Elle emploie nos MG90S simulés, les antennes et les tiges de 105 mm pour l’essai DIY. Le test vérifie les quatre zones et le couple nul à chaque seconde pendant deux minutes simulées. Les interférences de l’électronique sont vérifiées séparément sur les solides, hors dynamique.

### Vérifications effectuées

Sur la version courante de l’Atelier, les 20 émotions, le double hochement, le dodo en cours de suivi et le réveil interrompant le recentrage passent leurs contrôles. Avec la synthèse vocale française de Windows, « fais dodo » endort le simulateur, « oui » le laisse endormi et « réveille-toi » le réveille. Un essai avec le connecteur MCP et un vrai serveur local a confirmé quatre charges positives en dodo, zéro couple, puis neuf axes actifs au réveil. Ces tests exercent le logiciel sans micro physique ni servos branchés.

### Reproduire les mesures

Avec Python, MuJoCo, NumPy et SciPy, utiliser la commande ci-dessous depuis le dépôt DIY. Pillow sert au rendu et manifold3d au contrôle des solides. Le dossier passé en argument est un checkout du dépôt Pollen à la révision indiquée plus haut.

```sh
python simulation/comparer-dodo-pollen.py ../reachy_mini --volumes --image dodo-pollen-diy.png
python simulation/verifier-appui.py
python simulation/verifier-suivi.py
python simulation/verifier-emotions.py
```

[arbre]: https://github.com/pollen-robotics/reachy_mini/tree/77e6fbcb2c7e7486698359ff9f907721aee5cb08
[readme]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/README.md#license
[daemon]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/daemon/backend/abstract.py#L1218
[trouble]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/docs/source/troubleshooting.md
[mjcf]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/descriptions/reachy_mini/mjcf/reachy_mini.xml
[desc]: https://github.com/pollen-robotics/reachy_mini/tree/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/descriptions
[kin]: https://github.com/pollen-robotics/reachy_mini/tree/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/kinematics
[motion-guide]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/skills/motion-philosophy.md
[back]: https://github.com/pollen-robotics/reachy_mini/tree/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/daemon/backend
[io]: https://github.com/pollen-robotics/reachy_mini/tree/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/io
[lock]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/daemon/robot_app_lock.py
[vision]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/vision/face_tracking.py
[calib]: https://github.com/pollen-robotics/reachy_mini/tree/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/tools/camera_calibration
[doa]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/examples/sound_doa.py
[dsp]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/media/audio_doa.py
[media]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/media/media_server.py
[tools]: https://github.com/pollen-robotics/reachy_mini/tree/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/tools
[moves]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/motion/recorded_move.py
[apps]: https://github.com/pollen-robotics/reachy_mini/tree/77e6fbcb2c7e7486698359ff9f907721aee5cb08/src/reachy_mini/apps
[ts]: https://github.com/pollen-robotics/reachy_mini/tree/77e6fbcb2c7e7486698359ff9f907721aee5cb08/ts
[ai]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/skills/ai-integration.md
[ha]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/docs/source/integrations/home_assistant.md
[imu]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/examples/imu_example.py
[tests]: https://github.com/pollen-robotics/reachy_mini/tree/77e6fbcb2c7e7486698359ff9f907721aee5cb08/tests
[ci]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/.github/workflows/reachy_mini_physical_ci.yml
[openapi]: https://github.com/pollen-robotics/reachy_mini/blob/77e6fbcb2c7e7486698359ff9f907721aee5cb08/scripts/generate_openapi.py
