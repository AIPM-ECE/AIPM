# Contrat d'API AIPM (v0.1)

Ce contrat permet à chacun d'avancer sans attendre les autres : l'interface (Varèse) et l'intégration Moodle / Boostcamp (Omar) appellent ces routes, le back-end (Elfried) les respecte. Toute modification passe par une pull request qui met ce fichier à jour.

La documentation interactive est générée par FastAPI : lancer l'API puis ouvrir `http://localhost:8000/docs`.

## Routes disponibles

### `GET /health`

Vérifie que l'API répond.

```json
{"statut": "ok"}
```

### `POST /projects`

Crée un espace projet. Corps : `{"nom": "AIPM"}` (1 à 200 caractères, sans `<`, `>` ni retour à la ligne, sinon **422**). Réponse (201) :

```json
{"id": 1, "nom": "AIPM", "phase": "cadrage"}
```

### `GET /projects`

Liste les espaces projet, au même format.

### `POST /projects/{projet_id}/ask`

Pose une question dans un espace projet. `projet_id` est un entier ; un projet inconnu renvoie **404**. Chaque question et sa réponse sont enregistrées de façon anonyme (le rôle, jamais la personne).

Corps :

```json
{"question": "Quels documents faut-il rendre au jalon 2 ?", "role": "chef_de_projet"}
```

`role` vaut `membre`, `chef_de_projet`, `tuteur` ou `admin` (par défaut `membre`). Il viendra de la connexion (Entra ID ou LTI) une fois l'authentification en place.

Réponse :

```json
{
  "texte": "Au jalon 2, il faut rendre le Project Plan et le registre des risques [1].",
  "citations": [{"numero": 1, "document": "Syllabus PBP", "section": "Livrables", "page": 3}],
  "confiance": 0.82,
  "etiquette": "Règle ECE",
  "refus": false
}
```

- `etiquette` : `Règle ECE` ou `Bonne pratique générale`, `null` en cas de refus.
- `refus` : `true` quand aucun passage ne dépasse le seuil de confiance. Le texte oriente alors vers le tuteur. L'interface l'affiche autrement qu'une réponse normale.
- `confiance` : meilleur score de similarité, entre 0 et 1. Sous le seuil (0,79 pour l'instant), l'agent refuse.
- `page` : numéro de page pour un PDF, `null` sinon.
- Sans clé DeepSeek (`LLM_API_KEY` vide), `texte` est en **mode démonstration** : il liste les passages trouvés au lieu d'une réponse rédigée. Le format ne change pas.

## Routes prévues (à préciser ensemble)

| Route | Rôle | Responsable |
|---|---|---|
| `GET /projects/{id}` | Équipe, rôles, phase, artefacts | Elfried |
| `POST /feedback` | Pouce haut ou bas, commentaire | Elfried, Jessica |
| `GET /sources` | Sources indexées, version, date | Elfried |
| `POST /lti/login`, `POST /lti/launch` | Lancement depuis Moodle (LTI 1.3) | Omar |
| `WS /projects/{id}/chat` | Chat en temps réel | Elfried, Varèse |
