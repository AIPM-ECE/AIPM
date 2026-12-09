# eval/ : jeu de test des 60 questions

**Responsable** : Jessica · branche `jessica/tests-integration`

## Ce qui va ici

- `questions/questions.csv` : les 60 questions (50 de gestion de projet, 10 hors périmètre).
- Les tests pytest qui rejouent ces questions contre l'API et calculent les indicateurs.
- Les résultats de chaque version, pour comparer.

## Format de `questions.csv`

| Colonne | Contenu |
|---|---|
| `id` | Q01, Q02… |
| `question` | La question, telle qu'un étudiant la poserait |
| `role` | `membre`, `chef_de_projet`, `tuteur` ou `admin` |
| `theme` | planification, réunions, risques, rapports, règles ECE, hors périmètre |
| `reponse_reference` | La réponse attendue, en une ou deux phrases |
| `sources_attendues` | Document et section qui doivent être cités |
| `doit_refuser` | `oui` pour les 10 questions hors périmètre |

## Indicateurs

Exactitude (0, 1 ou 2 par deux évaluateurs), sources correctes, refus corrects, taux d'hallucination (cible 5 % au plus), temps de réponse. Le jeu sert aussi à régler le seuil de confiance.
