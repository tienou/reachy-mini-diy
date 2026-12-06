# Dodo et réveil sur le Raspberry Pi 4

Le micro de la Flex reste à l’écoute pendant le sommeil. Vosk reconnaît « fais dodo » et « réveille-toi » sur le Pi. Le pilote termine une trajectoire en cours même après une perte de Wi-Fi. Au réveil, il redresse d’abord la tête, utilise la direction du mot de réveil puis affine avec les visages détectés par la caméra USB du grand œil. Il estime l’orientation à partir de la pose commandée aux MG90S.

## Préparer le premier essai

1. Sur Raspberry Pi OS 64 bits, copier le dépôt complet et le modèle Vosk français décompressé dans `models/fr`. Celui de l’Atelier de bureau se trouve dans `resources/models/fr`.
2. Installer les dépendances dans un environnement Python. Exemple pour Raspberry Pi OS Bookworm, à lancer à la racine du dépôt.

   ```sh
   sudo apt install python3-venv python3-opencv opencv-data python3-gpiozero python3-serial python3-usb libportaudio2 libglfw3 libegl1
   python3 -m venv --system-site-packages .venv-pi
   . .venv-pi/bin/activate
   pip install 'numpy<2' mujoco==3.4.0 sounddevice vosk
   cp pi4/config.exemple.json pi4/config.local.json
   ```

3. Rendre le module constructeur `xvf_host.py` de la reSpeaker Flex importable par Python, via `PYTHONPATH` vers son dossier. Donner au compte qui lance le pilote l’accès aux périphériques audio, vidéo, USB, série et GPIO. Vérifier la détection avec `python -m sounddevice` et les chemins dans `/dev/v4l/by-id/` et `/dev/serial/by-id/`.
4. Dans la copie de configuration, saisir le micro, la caméra et le fichier de cascade OpenCV présents sur ce Pi. Régler `flex.zero_deg` en parlant de face et choisir le signe pour qu’un son à gauche donne un angle positif. La caméra attend les quatre paramètres normalisés `[2·fx/largeur, 2·fy/hauteur, 2·cx/largeur−1, 2·cy/hauteur−1]`. Les valeurs proposées servent au premier essai.
5. Avec les périphériques USB branchés, lancer le pilote avec les sorties moteur simulées.

   ```sh
   python simulation/compagnon_pi.py pi4/config.local.json --simulation
   ```

   Prononcer « réveille-toi », puis « fais dodo ». Pendant la descente, déconnecter le Wi-Fi. Une fois la tête posée, le journal doit indiquer `endormi`. Dire « réveille-toi » en restant hors ligne. Le Pi doit revenir à `éveillé`.

## Passer aux neuf servos

Installer sur la Servo 2040 le MicroPython de Pimoroni pour cette carte et y copier [main.py](servo2040/main.py). Renseigner son port USB dans la configuration. Pour chaque sortie JR, mesurer et saisir des couples `[angle du modèle en degrés, impulsion en µs]` par angle croissant. Le sens dépend du montage du palonnier. Les tables vides interdisent la mise en puissance. La plage du protocole est de 500 à 2500 µs, les limites réelles se mesurent sur chaque moteur.

Les prises JR 13, 1, 3, 5, 7, 9, 11, 17 et 15 commandent respectivement le lacet, les six biellettes, puis les antennes droite et gauche. Vérifier le câblage de Q2 (BCM27, commande active au niveau haut), l’isolement de VBUS et le sens des servos. [Schéma et séquence de puissance](../pollen-diy/montage-fixations.md)

Démarrer tête physiquement posée sur le corps, avec les antennes en position dodo. Les MG90S ne fournissent aucun retour de position au Pi. Une fois le calibrage et les courses contrôlés, lancer :

```sh
python simulation/compagnon_pi.py pi4/config.local.json --tete-posee
```

Le pilote coupe les PWM et Q2 en fin de descente. Un arrêt normal du programme demande le dodo. L’interrupteur général coupe également le Pi et les micros, ce qui arrête l’écoute. Le cycle et la visée ont été testés sur le simulateur. La charge CPU du Pi, le sens des axes, le placement des micros et le câblage de puissance restent à vérifier sur l’assemblage réel.
