# Matériel et outils : ce que disent les documentations officielles

Faits tirés des sites officiels des fabricants et des projets (lus le 13/12/2026). Les prix ne sont pas donnés ici, sauf s'ils figurent sur la page officielle : demander des devis.

## Arduino Uno R3

- Carte à microcontrôleur ATmega328P, la plus documentée de la famille Arduino pour débuter.
- 14 broches numériques (dont 6 en PWM), 6 entrées analogiques, horloge 16 MHz, port USB.
- Pas de Wi-Fi : il faut un module en plus pour envoyer des données sur Internet.
- Exemple : lire un capteur d'humidité analogique et allumer une LED quand la terre est sèche.

Source : [UNO R3 – Arduino Documentation](https://docs.arduino.cc/hardware/uno-rev3/).

## ESP32

- Puce avec Wi-Fi et Bluetooth intégrés, pensée pour les objets connectés et les appareils sur batterie (modes basse consommation).
- Fonctionne de −40 °C à +125 °C ; peu de composants externes nécessaires.
- Exemple : un capteur qui envoie ses mesures toutes les 10 minutes à un serveur, puis se met en veille pour économiser la batterie.

Source : [ESP32 – Espressif Systems](https://www.espressif.com/en/products/socs/esp32).

## Raspberry Pi 5

- Un vrai petit ordinateur (Linux) : processeur 4 cœurs Arm Cortex-A76 à 2,4 GHz, de 1 à 16 Go de mémoire.
- Wi-Fi, Bluetooth 5.0, Ethernet, 2 sorties HDMI 4K, 4 ports USB, connecteur GPIO 40 broches. Alimentation USB-C 5 V / 5 A.
- Exemple : héberger une petite base de données et un tableau de bord dans le même boîtier, ou faire de la vision par caméra.

Source : [Raspberry Pi 5 – raspberrypi.com](https://www.raspberrypi.com/products/raspberry-pi-5/).

## MQTT (communication des objets connectés)

- Protocole standard (OASIS) de messagerie pour l'IoT, sur le principe publier/s'abonner, très léger : il tourne sur de petits microcontrôleurs.
- Trois niveaux de qualité de service : 0 (au plus une fois), 1 (au moins une fois), 2 (exactement une fois).
- Chiffrement possible avec TLS.
- Exemple : l'ESP32 publie « humidite = 32 » sur un sujet ; l'application mobile, abonnée à ce sujet, reçoit la valeur.

Source : [MQTT – mqtt.org](https://mqtt.org/).

## Applications mobiles : Flutter et React Native

- Flutter : une seule base de code en langage Dart pour Android, iOS, web, Windows, macOS et Linux ; l'interface est faite de widgets.
- React Native : des applications natives Android et iOS écrites en JavaScript avec React ; le site recommande de démarrer avec Expo.
- Choisir selon les compétences de l'équipe : JavaScript connu → React Native ; sinon Flutter se prend en main vite.

Sources : [Flutter documentation](https://docs.flutter.dev/) ; [React Native](https://reactnative.dev/).

## Firebase et Streamlit

- Firebase (Google) : stocker et synchroniser les données d'une appli sans gérer de serveur, gérer la sécurité des données des utilisateurs, héberger un site.
- Streamlit : faire une application web de données en Python simple, sans écrire de partie front-end ; déploiement gratuit possible sur Streamlit Community Cloud.
- Exemple : Firebase pour les comptes et les données d'une appli mobile ; Streamlit pour un tableau de bord de démonstration en Python.

Sources : [Firebase documentation](https://firebase.google.com/docs) ; [Streamlit documentation](https://docs.streamlit.io/).
