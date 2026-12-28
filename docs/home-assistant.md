# Reachy Mini DIY pour Home Assistant

Cette intégration utilise le courtier MQTT déjà configuré dans Home Assistant et le compagnon du Raspberry Pi. Elle ne pilote pas directement les servos. Elle peut être installée avant la mise en service du robot. Les entités restent indisponibles en l’absence de données fraîches.

## Installation

1. Vérifier que l’intégration MQTT fonctionne. Ajouter le dépôt `tienou/reachy-mini-diy` comme intégration dans la Marketplace Home Assistant ou HACS. Garder les versions stables. Les préversions du simulateur ne sont pas des mises à jour de ce composant.
2. Télécharger l’intégration et redémarrer Home Assistant si le gestionnaire le demande.
3. Dans les appareils et services, ajouter **Reachy Mini DIY** avec l’identifiant MQTT du robot, par défaut `reachy`. Un second robot utilise une autre entrée et un préfixe distinct.
4. Activer MQTT sur le Pi avec le même préfixe. Si la découverte MQTT générique était déjà active, éviter les doublons en passant `mqtt.decouverte` à `false` côté Pi. Pour autoriser les commandes et les horaires, le Pi doit également avoir `mqtt.commandes` à `true`. Restreindre les droits du compte MQTT au préfixe du robot.

## Fonctionnement

Deux boutons permettent de lancer le dodo ou le réveil. Un réveil MQTT prend le profil de scénario. L’horaire calme a priorité sur tous les profils. Le radar publie sa présence pendant le sommeil. Une présence ne réveille pas le robot.

Les deux entités d’heure règlent le début et la fin du mode calme à la minute près. Le Pi utilise son horloge locale et conserve les derniers réglages validés sur disque. Un changement n’apparaît qu’après confirmation. Le réglage initial est 20 h 30 à 8 h, heure de Paris. Deux heures identiques désactivent la plage.

Les autres entités présentent l’état, l’origine du réveil, le profil, l’attention, l’expression, les cibles, le climat, les niveaux lumineux bruts, la consigne de luminosité des yeux, la proximité et le diagnostic des périphériques. Les mesures manquantes ne sont pas remplacées par des zéros. Les données du capteur optique sont ignorées pendant le sommeil. Ni image ni audio ne sont transmis à cette intégration.

## Réglages du compagnon 1.1

L’appareil regroupe 35 entités, dont 19 paramètres, deux boutons et 14 indications. Les 18 entités initiales conservent leurs identifiants. Le compagnon du Pi doit transmettre les nouveaux paramètres pour les rendre disponibles. Les commandes à distance requièrent `mqtt.commandes` activé sur le Pi.

| Réglage | Fonction et valeur initiale |
|---|---|
| Profil vocal et profil scénario | Curieux à la voix et discret par scénario. Choix entre calme, discret et curieux. |
| Profil forcé | Automatique. Un choix manuel remplace les deux profils d’origine en dehors des heures calmes. |
| Début et fin du mode calme | De 20 h 30 à 8 h, heure de Paris. Les heures calmes restent prioritaires. |
| Horaires distincts le week-end | Désactivés. Une fois activés, les deux heures du week-end s’appliquent le samedi et le dimanche selon le jour civil local. À minuit, la plage du nouveau jour prend le relais. Deux heures identiques désactivent la plage correspondante. |
| Luminosité automatique et manuelle | LTR-303 en automatique. En désactivant le mode automatique, la consigne manuelle de 0 à 100 % prend effet, initialement 32 %. En mode calme le plafond reste à 22 %. Les yeux s’éteignent en dodo. |
| Intensité des mouvements de suivi | 100 % par défaut. À 0 %, la tête revient au centre et les yeux cessent de suivre. Les trajectoires de réveil et de dodo restent entières. |
| Suivi des visages | Activé. Une désactivation ferme la caméra du compagnon. |
| Suivi de la voix | Activé. La désactivation coupe la visée sonore et laisse les commandes vocales locales actives. |
| Réaction aux gestes | Activée. Commande les réactions de proximité et les saluts. Les distances valides restent consultables après désactivation. |
| Seuil de proximité | De 75 à 380 mm, initialement 145 mm. Détermine le déclenchement de l’expression de surprise. |
| Volume de la voix | Consigne de sortie de 0 à 100 %, initialement 40 %. Nécessite un mélangeur ALSA de lecture configuré sur le Pi. Le diagnostic indique son état. Ce réglage ne fournit aucune synthèse vocale. |
| Expression imposée | Automatique, neutre, attentif, calme, joie, surpris ou clin d’œil. S’applique aux yeux pendant l’éveil. |
| Dodo après inactivité | 0 désactive la fonction. De 1 à 240 minutes, la présence radar, la parole, un visage suivi, une proximité reconnue ou une commande réinitialisent le délai. Aucun réveil par présence. |
| Confidentialité caméra | Désactivée par défaut. Une activation ferme la capture du compagnon même si le suivi des visages est activé. La confidentialité ne commande ni l’alimentation USB ni les programmes tiers. |

Le Pi valide chaque modification, remplace son fichier local de façon atomique et publie le résultat. En cas de panne réseau, il conserve ces valeurs et continue de fonctionner. Un redémarrage de HA ne rejoue aucune ancienne commande. Les réglages de simulation sont isolés de ceux du robot.

## Contrat MQTT

Les sujets sont relatifs au préfixe de chaque appareil. Les commandes et mesures ne sont pas retenues. Le compagnon doit publier un contexte au moins toutes les cinq secondes, même en dodo. Un contexte absent depuis quinze secondes rend l’appareil indisponible.

| Sujet | Charge utile |
|---|---|
| disponible, radar/disponible | online ou offline |
| etat | État du robot |
| cibles | Entier de 0 à 3 |
| diagnostic | Objet JSON avec bilan et états des périphériques |
| contexte | Objet JSON avec profil, origine, attention, expression, temperature, humidite, lumiere_brute, ir_brut, luminosite, proximite_mm, debut_calme, fin_calme, commandes et reglages selon disponibilité |
| commande | DODO ou REVEIL |
| reglages/set | Objet JSON partiel sans rétention, par exemple `{"debut_calme":"20:30"}`, `{"suivi_voix":false}` ou `{"inactivite_min":30}`. Les clés et limites figurent dans `custom_components/reachy_mini/settings.py`. Le contexte confirme chaque valeur. |

La release de cette intégration contient uniquement le composant Home Assistant. Elle ne met à jour ni le Raspberry Pi, ni le DualEye, ni le programme de bureau. Un ancien compagnon qui ne publie pas le contexte doit être actualisé séparément.

## Distribution

Chaque version stable de cette intégration utilise un tag numérique sans préfixe v. Le numéro doit correspondre au champ version du manifeste. L’archive `reachy_mini.zip` contient directement le manifeste et les modules. Le workflow dédié assemble les futures releases sur demande et teste le protocole. Les mises à jour de bureau utilisent leur propre workflow et leurs propres préversions.
