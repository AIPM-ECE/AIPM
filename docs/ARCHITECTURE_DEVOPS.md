# Architecture DevOps et d'exploitation d'AIPM

> Responsable : Abdoul Jalil DIABY (Exploitation / Production) · Version du 10/12/2026
> Mise en œuvre : `infra/`, `docker/`, `.github/workflows/`

## 1. Principes

| Principe | Traduction concrète |
|---|---|
| Microservices sur Kubernetes, un seul VPS | **K3s** (distribution Kubernetes certifiée CNCF, livrée en un seul binaire, conçue pour les petites machines) sur le VPS. Chaque service est un Deployment ou un StatefulSet avec son image, ses sondes, ses ressources et ses règles réseau. |
| Build once, deploy many | L'image testée par la CI est celle publiée sur GHCR (transmise, jamais reconstruite) puis déployée **par digest** en staging puis en prod, avec le même chart Helm. |
| Zéro secret dans le code, les images et etcd | Vault est la seule source. Le **Vault Agent Injector** écrit les secrets dans un volume mémoire du pod au démarrage ; aucun objet `Secret` Kubernetes applicatif. |
| Tout en code | Chart Helm, plateforme (manifestes K3s), Vault (Terraform), VPS (Ansible), pipelines (GitHub Actions). |
| Défense en profondeur | Pod Security Standards « restricted », NetworkPolicies en refus par défaut, conteneurs non-root en lecture seule, API Kubernetes non exposée (tunnel SSH), audit API et Vault, TLS partout côté public. |
| Zéro coupure, retour arrière automatique | Mises à jour progressives (`maxUnavailable: 0`), PodDisruptionBudget, sondes de démarrage/disponibilité, `helm --rollback-on-failure`, `helm rollback` si les smoke tests échouent. |

## 2. Vue d'ensemble

```mermaid
flowchart LR
  dev[Développeur<br/>WebStorm] -->|PR| ci[GitHub Actions<br/>CI : tests, CodeQL, Trivy, ZAP]
  ci -->|fusion| cd[GitHub Actions<br/>CD]
  cd -->|image testée| ghcr[(GitHub Container<br/>Registry)]
  cd -->|tunnel SSH restreint + helm| api6443[API K3s]

  subgraph vps[VPS · K3s]
    traefik[Traefik ingress<br/>TLS cert-manager] --> front[frontend]
    traefik --> api[api x2..4<br/>HPA]
    vault[Vault + injector]
    traefik --> graf[Grafana]
    subgraph prod[namespace aipm-prod]
      api --> db[(PostgreSQL<br/>pgvector)]
      api --> obj[(Stockage S3)]
    end
    vault -. secrets en mémoire .-> prod
    prom[Prometheus<br/>Alertmanager] --> graf
  end
  ghcr -->|pull par digest| vps
```

## 3. Le cluster

| Namespace | Contenu | Niveau PSS |
|---|---|---|
| `kube-system` | K3s : Traefik (ingress), CoreDNS, metrics-server, local-path (volumes), contrôleur Helm | — |
| `cert-manager` | Certificats Let's Encrypt (ClusterIssuer `letsencrypt`, défi HTTP-01) | baseline |
| `vault` | Vault 2.2 (raft, 1 nœud), Vault Agent Injector ; jamais exposé sur Internet | baseline |
| `monitoring` | kube-prometheus-stack : Prometheus, Alertmanager, Grafana (`grafana.<domaine>`), node-exporter, kube-state-metrics | privileged |
| `aipm-prod` | Release Helm `aipm` : api (2 à 4 pods, HPA), frontend (2), db, objets, CronJobs | **restricted** |
| `aipm-staging` | Même chart, ressources réduites, 1 pod par service | **restricted** |
| `aipm-cicd` | ServiceAccount `github-deployer` (droits limités à aipm-staging et aipm-prod) | restricted |

La plateforme est installée par **Ansible** qui dépose des manifestes `HelmChart` dans `/var/lib/rancher/k3s/server/manifests/` : le contrôleur Helm intégré à K3s les installe et les maintient, sans binaire Helm sur le VPS.

**K3s durci** : chiffrement des Secrets au repos, `protect-kernel-defaults`, journal d'audit de l'API, etcd intégré avec snapshots toutes les 12 h (14 conservés), rotation des journaux des conteneurs, API (6443) jamais ouverte sur Internet.

**Dimensionnement conseillé** : 4 vCPU, 16 Go de RAM, 80 Go SSD, Ubuntu 24.04. Chaque pod de l'API charge le modèle de recherche (1,2 à 1,8 Gio) : avec 8 Go, staging et production tiennent à peine, avec un seul pod d'API chacun.

> **MinIO** : les images officielles `minio/minio` ont été retirées de Docker Hub en octobre 2025. Le chart utilise l'image maintenue par Chainguard, compatible. Alternative à moyen terme : Garage ou SeaweedFS.

## 4. Le chart Helm `infra/helm/aipm`

| Objet | Rôle |
|---|---|
| Deployment `aipm-api` + Service + HPA (1→2, CPU 70 %) + PDB | FastAPI, `/api` derrière Traefik, `UVICORN_ROOT_PATH=/api` |
| Deployment `aipm-frontend` + Service + PDB | Next.js `standalone` (activé dès que le front existe) |
| StatefulSet `aipm-db` + PVC 10 Gi | PostgreSQL 16 + pgvector, uid 999, initdb par ConfigMap |
| StatefulSet `aipm-objets` + PVC 20 Gi | Stockage S3, uid 65532 |
| Conteneur d'init `migrations` (pods de l'API) | `docker/migrer.py` : schéma Alembic à jour avant l'API, sous verrou |
| CronJob `aipm-ingestion` (suspendu) + PVC sources | Indexation à la demande (`kubectl create job --from=cronjob/...`) |
| CronJob `aipm-sauvegarde` + PVC | `pg_dump` chaque nuit à 03:15 (heure de Paris), rétention 14 j |
| Ingress + Middlewares Traefik | TLS, en-têtes de sécurité, limitation de débit par IP, retrait du préfixe `/api` |
| NetworkPolicies | Refus par défaut ; Traefik → api/front ; api/ingestion/sauvegarde → db ; api/ingestion → objets ; db et objets sans sortie sauf Vault et DNS |
| Job `aipm-volumes-<révision>` | Monte les volumes des CronJobs pour que local-path les crée (sinon `helm --wait` échoue) |
| PrometheusRule | Erreurs 5xx, réponses lentes, redémarrages en boucle, déploiement incomplet, volume plein, sauvegarde en échec ou absente depuis 26 h, certificat à moins de 14 jours |

Tous les pods : `runAsNonRoot`, `seccompProfile: RuntimeDefault`, `readOnlyRootFilesystem`, `capabilities: drop ALL`, `allowPrivilegeEscalation: false`, sondes et requêtes de ressources. Pas de limite CPU (évite le bridage), limites mémoire strictes.

## 5. Gestion des secrets (Vault)

1. Un Owner saisit ou génère les valeurs (`infra/scripts/vault-secrets.sh`) sous `kv/aipm/<env>/{llm,db,objets,entra}`.
2. Le pod démarre avec le ServiceAccount `aipm` de son namespace. Le **Vault Agent Injector** ajoute un conteneur d'init qui s'authentifie auprès de Vault (méthode **kubernetes**, rôle `aipm-<env>` lié à ce ServiceAccount et à ce namespace uniquement).
3. Le conteneur d'init écrit un fichier par variable dans `/vault/secrets` (volume en mémoire), puis s'arrête.
4. `docker/entrypoint.sh` charge ces fichiers dans l'environnement du seul processus applicatif. PostgreSQL et MinIO les lisent directement (`*_FILE`).

- **GitHub Actions** ne peut pas lire Vault. Il ne détient, dans les secrets de ses environnements, que le nécessaire pour déployer : une clé SSH limitée à un tunnel (compte `tunnel`, sans shell ni sudo, redirection vers `127.0.0.1:6443` seulement) et le jeton `github-deployer` (namespaces AIPM uniquement). Ceux de `production` ne sont lisibles que depuis `main`, après approbation.
- **Rotation** : nouvelle valeur dans Vault, puis action `rotation-secrets` : redémarrage de la base et du stockage (brève coupure), mot de passe PostgreSQL aligné sur Vault, puis redémarrage progressif de l'API.
- **Audit** : Vault journalise chaque accès ; l'API Kubernetes journalise l'accès aux Secrets (métadonnées seulement).
- **Contrôles automatiques** : gitleaks (historique Git), Trivy secret (images), contrôle de l'`ENV` des images, hadolint.

## 6. Images Docker optimisées

| Technique | Effet |
|---|---|
| Multi-stage (builder uv → runtime python 3.12 slim) | Ni uv, ni pip, ni compilateur, ni sources en production |
| Couche des dépendances séparée du code, caches BuildKit | Rebuild en secondes si seul le code change |
| Paquets du workspace en wheels (`--no-editable`) | Environnement virtuel seul, ~52 Mo |
| `.dockerignore` en liste blanche | Impossible d'embarquer `.env`, `.git` ou des sources de cours |
| uid 10001, compatible `readOnlyRootFilesystem` | Conforme au niveau « restricted » de Kubernetes |
| `HEALTHCHECK` en Python et sondes HTTP `/health` | Santé visible par Docker et par Kubernetes |
| Labels OCI (version, révision, date) | Chaque image renvoie à son commit |
| Front Next.js `standalone`, Node 24 Alpine, npm retiré, API en relatif `/api` | Image minimale, identique en staging et en prod |

## 7. CI/CD : uniquement GitHub

### CI (`ci.yml`), sur chaque pull request, sans secret

| Job | Bloquant si… |
|---|---|
| `python` : ruff, pytest + couverture | une erreur |
| `securite` : gitleaks (historique), pip-audit, bandit | secret, CVE connue, faille moyenne ou plus |
| `codeql` : analyse de code de GitHub (Python, workflows) | analyse en échec ; alertes affichées dans la PR et l'onglet Security |
| `images` : hadolint, build, non-root, pas de secret dans `ENV`, Trivy, SBOM | CVE critique corrigeable |
| `iac` : helm lint, kubeconform 1.37, Trivy, Compose, Terraform, ansible-lint | une seule anomalie |
| `frontend` : lint, build, image (dès que l'application existe) | une erreur |
| `integration` : pile Compose éphémère, tests de services, Selenium, OWASP ZAP | test rouge ou règle ZAP « FAIL » |

Job **CI OK** = seul check requis par la protection des branches. Actions épinglées par SHA de commit (leçon de la compromission de `trivy-action` en mars 2026), aucun `pull_request_target`.

### CD (`cd.yml`), à chaque fusion

| # | Étape | Si ça échoue |
|---|---|---|
| 1 | La même CI, rejouée sur le commit fusionné | arrêt |
| 2 | Publication sur GHCR des images **testées**, attestation de provenance signée, valeurs Helm par digest | arrêt |
| 3 | `develop` : staging automatique. `main` : approbation d'un Owner (environnement `production`) | — |
| 4 | `helm upgrade --rollback-on-failure` par le tunnel SSH | retour automatique |
| 5 | Smoke tests via le vrai domaine (santé, contrat, en-têtes de sécurité) | `helm rollback` |
| 6 | E-mail : échec, rétablissement ou déploiement réussi | sans effet |

Le workflow `exploitation.yml` regroupe les gestes manuels : état, rollback, sauvegarde, rotation des secrets, ingestion.

## 8. Exploitation

- **Supervision** : kube-prometheus-stack (Prometheus, Alertmanager, Grafana, règles par défaut nœud et Kubernetes) ; métriques HTTP de Traefik ; alertes de plateforme (Vault scellé, Traefik non lu) et alertes AIPM du chart ; tableau **AIPM · Exploitation** dans Grafana (`grafana.<domaine>`).
- **Notifications** : tickets GitHub ouverts et fermés automatiquement, GitHub envoie l'e-mail aux personnes assignées (échecs de livraison, sites injoignables, alertes Prometheus). `surveillance.yml` lit Alertmanager toutes les 15 minutes environ avec un compte limité à cette lecture : aucun identifiant GitHub ni serveur d'e-mail dans le cluster.
- **Sauvegardes** : `pg_dump` quotidien (CronJob), snapshots etcd K3s toutes les 12 h, données Vault (raft) sur volume. Copie hors site à ajouter (restic/rclone).
- **Mises à jour** : correctifs OS automatiques ; Dependabot (actions, images, Python, npm, Helm, Terraform) ; K3s et charts de plateforme épinglés dans `group_vars`, montés de version par PR.

## 9. Limites assumées et évolutions

| Limite | Évolution proposée |
|---|---|
| Un seul nœud = point unique de défaillance | Sauvegardes hors site et reconstruction testée ; 2 nœuds K3s supplémentaires si l'école adopte AIPM |
| Vault scellé après redémarrage (2 clés sur 3) | Auto-unseal via un KMS cloud |
| L'API n'expose pas de métriques métier | Route `/metrics` côté backend (jetons LLM, refus, confiance) |
| PostgreSQL en StatefulSet simple | Opérateur CloudNativePG (sauvegardes PITR, bascule) |
| Le CD a un accès entrant au VPS (tunnel SSH restreint) | GitOps (Argo CD) : le cluster va chercher ses mises à jour |
| État Terraform (structure de Vault) sur le poste d'un Owner | Backend distant chiffré |
| Un ServiceAccount pour tous les pods d'un environnement | Un ServiceAccount et un rôle Vault par composant |
