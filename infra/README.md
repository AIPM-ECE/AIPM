# infra/ : exploitation d'AIPM (Kubernetes K3s, CI/CD, VPS)

**Responsable** : Jalil (Exploitation / Production) · branche `jalil/devops-vps`
**Runbook** : [docs/EXPLOITATION.md](../docs/EXPLOITATION.md) · **Architecture** : [docs/ARCHITECTURE_DEVOPS.md](../docs/ARCHITECTURE_DEVOPS.md)

```
infra/
├── helm/aipm/        chart Helm de l'application (api, frontend, db, objets, CronJobs, Ingress,
│                     NetworkPolicies, HPA, PDB, alertes) + values staging / prod
├── ansible/          socle Linux durci + K3s + plateforme (cert-manager, Vault, Prometheus/Grafana + tableau de bord)
│                     déposée sous forme de manifestes HelmChart pour le contrôleur intégré à K3s
├── terraform/        Vault (auth kubernetes, AppRole Jenkins, politiques, audit) + dépôts Docker Hub
├── jenkins/          Jenkins + dind + SonarQube sur Docker Desktop (JCasC), accès cluster partagé,
│                     pipeline d'exploitation
├── compose/          pile Docker Compose de TEST (Jenkins) et de DÉVELOPPEMENT (poste)
└── scripts/          saisie des secrets dans Vault
```

## Démarrage rapide en local (Docker Desktop)

```bash
cd infra/compose
docker compose --env-file local.env -f compose.yaml -f compose.build.yaml up --build --wait
# API : http://localhost:8000/docs
```

## Règles non négociables

1. **Aucun secret** dans Git, une image, un `values.yaml` ou un objet `Secret` applicatif : tout vient de **Vault**.
2. Les images sont déployées **par digest** (`@sha256:...`), jamais `latest`.
3. Toute modification d'infra passe par une PR validée par la CI (`.github/workflows/ci.yml`).
4. La production ne change qu'à travers **Jenkins** (traçabilité, validation d'un Owner, rollback Helm).
5. L'API Kubernetes n'est jamais exposée sur Internet : tunnel SSH uniquement.
6. Les sources de cours restent sur le cluster (volume `aipm-sources`), jamais dans Git.
