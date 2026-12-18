# Technologies conseillées selon le type de projet

Source : bonnes pratiques générales et documentation officielle des outils cités (arduino.cc, espressif.com, flutter.dev, reactnative.dev, streamlit.io, sqlite.org, mqtt.org), rédigées par l'équipe AIPM.

Règle de base : partir des compétences de l'équipe. Une technologie que personne ne connaît coûte des semaines d'apprentissage. Toutes les options ci-dessous sont gratuites ou ont une version gratuite suffisante pour un prototype.

## Objet connecté (IoT)

| Partie | Option simple | Pourquoi |
|---|---|---|
| Carte électronique | ESP32 | Wi-Fi et Bluetooth intégrés : l'objet peut envoyer ses mesures sur Internet sans module en plus |
| Carte pour débuter | Arduino Uno | Très documentée, mais sans Wi-Fi : il faut ajouter un module pour communiquer |
| Ordinateur embarqué | Raspberry Pi | Si l'objet doit faire des calculs lourds, de la vidéo ou héberger un petit serveur |
| Programmation | Arduino IDE (C/C++) ou MicroPython | MicroPython si l'équipe connaît Python |
| Capteurs courants | humidité du sol capacitif, température et humidité de l'air, lumière, mouvement | Le capteur capacitif d'humidité du sol s'use moins que le modèle résistif |
| Envoi des données | MQTT (protocole léger pour objets connectés) ou requêtes HTTP | MQTT est le standard pour des petits messages fréquents |
| Alerte sur le téléphone | bot Telegram, notification push (Firebase Cloud Messaging) ou e-mail | Un bot Telegram est le plus rapide à mettre en place pour une démo |
| Tableau de bord | Streamlit, Node-RED ou une appli mobile simple | Node-RED se programme en reliant des blocs |
| Boîtier | impression 3D (fichiers faits sur Fusion 360, Onshape ou FreeCAD) | Prévoir l'alimentation : câble USB ou batterie |

Points de vigilance : la consommation d'énergie si l'objet est sur batterie, la portée du Wi-Fi, et l'étanchéité si l'objet est près de l'eau.

## Application mobile

| Besoin | Option simple | Option plus puissante |
|---|---|---|
| Première version | Application web adaptée au téléphone (site responsive ou PWA) | Application native |
| Une seule base de code pour Android et iOS | Flutter (langage Dart) | React Native (JavaScript) |
| Serveur et comptes utilisateurs | Firebase ou Supabase (base de données, connexion, notifications) | Serveur Python (FastAPI, Django) ou Node.js |
| Maquettes | Figma | — |

## Site web ou plateforme

| Besoin | Option simple | Option plus puissante |
|---|---|---|
| Prototype rapide en Python | Streamlit ou Flask | Django |
| Interface riche | HTML, CSS et JavaScript | React ou Vue.js |
| Base de données | SQLite | PostgreSQL |
| Mise en ligne | Streamlit Community Cloud, Render, Vercel ou GitHub Pages (site statique) | Serveur loué |

## Intelligence artificielle et données

| Besoin | Option simple | Option plus puissante |
|---|---|---|
| Analyse de données | Python avec pandas et matplotlib | Outils de tableau de bord (Power BI, Metabase) |
| Apprentissage automatique classique | scikit-learn | PyTorch ou TensorFlow |
| Modèle de langage (chatbot, résumé) | Modèle déjà entraîné en local avec Ollama, ou une API | Ajuster un modèle sur ses propres données |
| Modèles prêts à l'emploi | Hugging Face | — |

## Robotique et matériel

- Contrôle des moteurs et capteurs : Arduino ou ESP32 ; Raspberry Pi pour la vision ou des calculs plus lourds.
- Conception des pièces : Fusion 360, Onshape ou FreeCAD, puis impression 3D ou découpe laser au fablab.
- Simulation avant de construire : Tinkercad Circuits pour l'électronique simple.

## Outils pour toute l'équipe

- Code partagé : Git et GitHub (une branche par fonctionnalité, revue par une autre personne).
- Suivi des tâches : GitHub Projects, Trello ou Notion.
- Communication : un seul canal (Discord, Teams ou WhatsApp) et un compte rendu écrit après chaque réunion.
- Documentation : un fichier README qui explique comment installer et lancer le projet.

## Comment présenter sa recommandation

1. Dire pour chaque partie du projet la technologie choisie et pourquoi (compétences, coût, temps).
2. Donner une option de secours si la première ne marche pas.
3. Prévoir un test technique de 1 à 2 jours sur la partie la plus risquée.
