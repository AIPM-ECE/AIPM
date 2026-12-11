# eval/ : jeu de test des 60 questions

**Responsable** : Jessica · branche `jessica/tests-integration`

## Ce qui va ici

| Fichier | Rôle |
|---|---|
| `questions/questions.csv` | Les 60 questions : 50 de gestion de projet, 10 hors périmètre |
| `questions/questions_recherche.csv` | 6 questions pour mesurer la recherche : `mesurer_recherche.py --fichier eval/questions/questions_recherche.csv` |
| `evaluer.py` | Rejoue les questions contre l'API et calcule les indicateurs |
| `tests/` | Vérifie le format du jeu et la notation (lancé par la CI, sans API) |
| `resultats/` | Les résultats de chaque version, pour comparer |

Les tests qui rejouent le jeu contre une API démarrée sont dans
`tests/services/test_jeu_de_questions.py` (lancés par Jenkins, étape « Tests de services »).

## Format de `questions.csv`

| Colonne | Contenu |
|---|---|
| `id` | Q01 à Q60 |
| `question` | La question, telle qu'un étudiant la poserait |
| `role` | `membre`, `chef_de_projet`, `tuteur` ou `admin` |
| `theme` | planification, réunions, risques, rapports, règles ECE, hors périmètre |
| `etiquette_attendue` | `Règle ECE` ou `Bonne pratique générale` (vide si refus attendu) |
| `reponse_reference` | La réponse attendue, en une ou deux phrases |
| `sources_attendues` | `Document > section`, plusieurs séparées par ` ; ` (vide si refus attendu) |
| `doit_refuser` | `oui` pour les 10 questions hors périmètre |

Répartition : planification 12, réunions 8, risques 10, rapports 10, règles ECE 10,
hors périmètre 10.

**À valider par l'équipe** : les réponses de référence et les sources attendues de cette
version 0.1 s'appuient sur le syllabus GPM_1 v1.0 et le PMBoK. Elles sont à revoir dès que
la liste des 19 sources validées par M. Gray est figée (noms exacts des documents tels que
l'agent les cite).

## Lancer une évaluation

L'API doit tourner (par exemple avec `infra/compose/compose.build.yaml`) :

```bash
uv run python eval/evaluer.py --api-url http://localhost:8000 --version v0.1
```

Le script écrit dans `resultats/` :

- `AAAA-MM-JJ_HHMM.csv` : une ligne par question, avec deux colonnes
  `exactitude_evaluateur_1` et `exactitude_evaluateur_2` à remplir (0, 1 ou 2) ;
- `AAAA-MM-JJ_HHMM.json` : les indicateurs de la version.

Il renvoie le code 1 si les objectifs ne sont pas atteints : les 10 questions hors périmètre
refusées, au plus 5 % de réponses sans source, une médiane sous 4 s, et au moins une
réponse donnée (une version qui refuse tout ne passe pas).

## Indicateurs

| Indicateur | Calcul | Objectif |
|---|---|---|
| Refus corrects | Questions hors périmètre refusées / 10 | 100 % |
| Refus à tort | Questions de gestion de projet refusées / 50 | le plus bas possible |
| Sources correctes | Réponses qui citent un document attendu / réponses données | le plus haut possible |
| Étiquettes correctes | Étiquette ECE ou Pratique conforme / réponses données | le plus haut possible |
| Réponses sans source | Réponses données sans aucune citation / 60 (mesure du risque d'invention) | 5 % au plus |
| Temps de réponse | Médiane et 90e centile | médiane sous 4 s |
| Exactitude | 0, 1 ou 2 par deux évaluateurs, sur le CSV de résultats | à fixer (R01) |

Le jeu sert aussi à régler le seuil de confiance : on relance l'évaluation avec plusieurs
seuils et on garde celui qui refuse les 10 questions hors périmètre sans trop de refus à tort.

## Tests

```bash
uv run pytest eval/tests -q                                   # format et notation, sans API
API_URL=http://localhost:8000 uv run pytest tests/services -q  # jeu rejoué contre l'API
```
