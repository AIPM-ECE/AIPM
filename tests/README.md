# tests/ : tests d'exploitation (boîte noire)

Ces tests visent des **conteneurs démarrés**, pas le code importé. Ils complètent les tests
unitaires de chaque paquet (`agents/tests`, `backend/tests`, `ingestion/tests`) et ne sont pas
collectés par un simple `uv run pytest` (variables d'environnement requises).

| Dossier | Quoi | Lancé par |
|---|---|---|
| `services/` | Contrat HTTP de l'API (santé, `/ask`, validation, en-têtes, temps de réponse) | Jenkins, étape « Tests de services » ; smoke tests après déploiement |
| `e2e/` | Parcours navigateur avec Selenium (Swagger UI aujourd'hui, interface Next.js dès qu'elle existe) | Jenkins, étape « Tests E2E » |
| `securite/` | Règles du scan dynamique OWASP ZAP | Jenkins, étape « DAST » |

En local (pile lancée avec `infra/compose/compose.build.yaml`) :

```bash
API_URL=http://localhost:8000 uv run pytest tests/services -q
```

Responsables : Jessica (contenu des tests), Jalil (exécution dans le pipeline).
