# infra/ : Docker Compose et VPS

**Responsable** : Jalil · branche `jalil/devops-vps`

## Ce qui va ici

- `docker-compose.yml` qui lance tout en une commande :

| Service | Image | Rôle |
|---|---|---|
| `db` | `pgvector/pgvector:pg16` | PostgreSQL + pgvector : projets, rôles, passages indexés |
| `minio` | `minio/minio` | Fichiers : sources, livrables déposés, exports |
| `api` | construite depuis `backend/` | FastAPI |
| `frontend` | construite depuis `frontend/` | Next.js |
| `moodle` | à choisir avec Omar | Moodle de test pour l'intégration LTI |

- La configuration du VPS : accès, pare-feu, nom de domaine, HTTPS, sauvegardes de la base.

## Règles

- Les secrets viennent de `.env` (modèle : [.env.example](../.env.example)), jamais du dépôt.
- Les sources de cours sont copiées sur le VPS, pas dans Git (droit d'auteur).
