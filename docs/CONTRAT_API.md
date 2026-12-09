# Contrat d'API AIPM (v0.1)

Ce contrat permet à chacun d'avancer sans attendre les autres : l'interface (Varèse) et l'intégration Moodle / Boostcamp (Omar) appellent ces routes, le back-end (Elfried) les respecte. Toute modification passe par une pull request qui met ce fichier à jour.

La documentation interactive est générée par FastAPI : lancer l'API puis ouvrir `http://localhost:8000/docs`.

## Routes disponibles

### `GET /health`

Vérifie que l'API répond.

```json
{"statut": "ok"}
```

### `POST /projects/{projet_id}/ask`

Pose une question dans un espace projet.

Corps :

```json
{"question": "Quels documents faut-il rendre au jalon 2 ?", "role": "chef_de_projet"}
```

`role` vaut `membre`, `chef_de_projet`, `tuteur` ou `admin` (par défaut `membre`). Il viendra de la connexion (Entra ID ou LTI) une fois l'authentification en place.

Réponse :

```json
{
  "texte": "Au jalon 2, il faut rendre le Project Plan et le registre des risques [1].",
  "citations": [{"numero": 1, "document": "Syllabus PBP", "section": "Livrables"}],
  "confiance": 0.82,
  "etiquette": "Règle ECE",
  "refus": false
}
```

- `etiquette` : `Règle ECE` ou `Bonne pratique générale`, `null` en cas de refus.
- `refus` : `true` quand aucun passage ne dépasse le seuil de confiance. Le texte oriente alors vers le tuteur. L'interface l'affiche autrement qu'une réponse normale.
- `confiance` : meilleur score de similarité, entre 0 et 1.

## Routes prévues (à préciser ensemble)

| Route | Rôle | Responsable |
|---|---|---|
| `GET /projects`, `POST /projects` | Lister et créer les espaces projet | Elfried |
| `GET /projects/{id}` | Équipe, rôles, phase, artefacts | Elfried |
| `POST /feedback` | Pouce haut ou bas, commentaire | Elfried, Jessica |
| `GET /sources` | Sources indexées, version, date | Elfried |
| `POST /lti/login`, `POST /lti/launch` | Lancement depuis Moodle (LTI 1.3) | Omar |
| `WS /projects/{id}/chat` | Chat en temps réel | Elfried, Varèse |
