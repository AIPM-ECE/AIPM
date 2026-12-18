# Choisir ses technologies (langage, framework, base de données, matériel)

Source : bonnes pratiques générales de génie logiciel, rédigées par l'équipe AIPM.

Pour un projet d'étudiants, la meilleure technologie est celle que l'équipe connaît déjà, qui est gratuite et bien documentée. Une technologie nouvelle et à la mode fait perdre des semaines d'apprentissage.

## Critères de choix

- Compétences de l'équipe : au moins une personne doit déjà la maîtriser.
- Coût : préférer les outils gratuits et open source.
- Documentation et communauté : beaucoup de tutoriels et de réponses en ligne.
- Adapté au besoin : site web, application mobile, objet connecté, intelligence artificielle.
- Facile à déployer pour la démo.

## Options courantes

| Besoin | Option simple | Option plus puissante |
|---|---|---|
| Site ou appli web | Python + Streamlit ou Flask | JavaScript + React + Node.js |
| Application mobile | Application web adaptée au téléphone | Flutter ou React Native |
| Base de données | SQLite (un seul fichier, rien à installer) | PostgreSQL |
| Objet connecté | Arduino ou ESP32 | Raspberry Pi |
| Intelligence artificielle | Modèle déjà entraîné (local avec Ollama, ou API) | Entraîner son propre modèle |
| Partage du code | Git + GitHub | Git + GitHub avec intégration continue |

## Conseils

- Choisir vite (en une réunion) et ne plus changer sauf blocage grave.
- Faire un petit test technique de 1 à 2 jours sur le point le plus risqué avant de tout construire.
- Noter le choix et la raison dans la documentation du projet.
