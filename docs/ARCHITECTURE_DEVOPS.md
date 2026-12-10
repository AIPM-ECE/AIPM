# Architecture DevOps et d'exploitation d'AIPM

> Responsable : Abdoul Jalil DIABY (Exploitation / Production) · Version du 10/12/2026
> Mise en œuvre : `infra/`, `docker/`, `Jenkinsfile`, `.github/workflows/ci.yml`

## 1. Principes

| Principe | Traduction concrète |
|---|---|
| Microservices sur Kubernetes, un seul VPS | **K3s** (distribution Kubernetes certifiée CNCF, livrée en un seul binaire, conçue pour les petites machines) sur le VPS. Chaque service est un Deployment ou un StatefulSet avec son image, ses sondes, ses ressources et ses règles réseau. |
| Build once, deploy many | L'image testée dans Jenkins est celle publiée sur Docker Hub puis déployée **par digest** en staging puis en prod, avec le même chart Helm. |
| Zéro secret dans le code, les images et etcd | Vault est la seule source. Le **Vault Agent Injector** écrit les secrets dans un volume mémoire du pod au démarrage ; aucun objet `Secret` Kubernetes applicatif. |
| Tout en code | Chart Helm, plateforme (manifestes K3s), Vault (Terraform), VPS (Ansible), Jenkins (JCasC), pipelines (YAML, Jenkinsfile). |
| Défense en profondeur | Pod Security Standards « restricted », NetworkPolicies en refus par défaut, conteneurs non-root en lecture seule, API Kubernetes non exposée (tunnel SSH), audit API et Vault, TLS partout côté public. |
| Zéro coupure, retour arrière automatique | Mises à jour progressives (`maxUnavailable: 0`), PodDisruptionBudget, sondes de démarrage/disponibilité, `helm --rollback-on-failure`, `helm rollback` si les smoke tests échouent. |

## 2. Vue d'ensemble

```mermaid
flowchart LR
  dev[Développeur<br/>WebStorm] -->|PR| gh[GitHub]
  gh -->|CI : GitHub Actions| gh
  gh -->|scan 5 min| jk[Jenkins + SonarQube<br/>Docker Desktop]
  jk -->|push image testée| dh[(Docker Hub)]
  jk -->|AppRole| vault
  jk -->|tunnel SSH + helm| api6443[API K3s]

  subgraph vps[VPS · K3s]
    traefik[Traefik ingress<br/>TLS cert-manager] --> front[frontend]
    traefik --> api[api x2..4<br/>HPA]
    traefik --> vault[Vault + injector]
    traefik --> graf[Grafana]
    subgraph prod[namespace aipm-prod]
      api --> db[(PostgreSQL<br/>pgvector)]
      api --> obj[(Stockage S3)]
    end
    vault -. secrets en mémoire .-> prod
    prom[Prometheus<br/>Alertmanager] --> graf
  end
  dh -->|pull par digest| vps
```

## 3. Le cluster

| Namespace | Contenu | Niveau PSS |
|---|---|---|
| `kube-system` | K3s : Traefik (ingress), CoreDNS, metrics-server, local-path (volumes), contrôleur Helm | — |
| `cert-manager` | Certificats Let's Encrypt (ClusterIssuer `letsencrypt`, défi HTTP-01) | baseline |
| `vault` | Vault 2.2 (raft, 1 nœud), Vault Agent Injector ; `vault.<domaine>` pour Jenkins, limitation de débit | baseline |
| `monitoring` | kube-prometheus-stack : Prometheus, Alertmanager, Grafana (`grafana.<domaine>`), node-exporter, kube-state-metrics | privileged |
| `aipm-prod` | Release Helm `aipm` : api (2 à 4 pods, HPA), frontend (2), db, objets, CronJobs | **restricted** |
| `aipm-staging` | Même chart, ressources réduites, 1 pod par service | **restricted** |
| `aipm-cicd` | ServiceAccount `jenkins-deployer` (droits limités à aipm-staging et aipm-prod) | restricted |

La plateforme est installée par **Ansible** qui dépose des manifestes `HelmChart` dans `/var/lib/rancher/k3s/server/manifests/` : le contrôleur Helm intégré à K3s les installe et les maintient, sans binaire Helm sur le VPS.

**K3s durci** : chiffrement des Secrets au repos, `protect-kernel-defaults`, journal d'audit de l'API, etcd intégré avec snapshots toutes les 12 h (14 conservés), rotation des journaux des conteneurs, API (6443) jamais ouverte sur Internet.

**Dimensionnement conseillé** : 4 vCPU, 8 Go de RAM, 80 Go SSD, Ubuntu 24.04.

> **MinIO** : les images officielles `minio/minio` ont été retirées de Docker Hub en octobre 2025. Le chart utilise l'image maintenue par Chainguard, compatible. Alternative à moyen terme : Garage ou SeaweedFS.

## 4. Le chart Helm `infra/helm/aipm`

| Objet | Rôle |
|---|---|
| Deployment `aipm-api` + Service + HPA (2→4, CPU 70 %) + PDB | FastAPI, `/api` derrière Traefik, `UVICORN_ROOT_PATH=/api` |
| Deployment `aipm-frontend` + Service + PDB | Next.js `standalone` (activé dès que le front existe) |
| StatefulSet `aipm-db` + PVC 10 Gi | PostgreSQL 16 + pgvector, uid 999, initdb par ConfigMap |
| StatefulSet `aipm-objets` + PVC 20 Gi | Stockage S3, uid 65532 |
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

- **Jenkins** n'a qu'une identité AppRole (secrets Docker locaux) ; Docker Hub, SonarQube, GitHub, clé SSH et jeton Kubernetes sont lus dans Vault à chaque build, masqués dans les logs. Jenkins **ne peut pas** lire les secrets applicatifs.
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

## 7. Les deux pipelines

### CI — GitHub Actions (`.github/workflows/ci.yml`)
Sur chaque PR et push vers `develop`/`main`, sans secret : `python` (ruff, pytest + couverture), `securite` (gitleaks, pip-audit, bandit), `images` (hadolint, build, Trivy → onglet Security), `iac` (helm lint + kubeconform 1.37, compose, terraform, ansible-lint), `frontend`. Job **CI OK** = seul check requis par la protection des branches. Actions épinglées par SHA (leçon de la compromission de `trivy-action` en mars 2026), aucun `pull_request_target`.

### CD — Jenkins (`Jenkinsfile`)

| # | Étape | Bloquant si… |
|---|---|---|
| 1 | Qualité et sécurité du code (parallèle) : ruff, pytest, gitleaks, pip-audit, bandit, hadolint, trivy config, **helm lint + kubeconform + trivy sur les manifestes** | une seule anomalie bloquante |
| 2 | SonarQube + Quality Gate | gate rouge |
| 3 | Build des images (BuildKit, labels OCI) | échec |
| 4 | Hygiène (non-root, pas de secret dans `ENV`), Trivy image, SBOM CycloneDX | root, secret, CVE critique corrigeable |
| 5 | Environnement éphémère Docker Compose (secrets jetables) | service non sain en 4 min |
| 6 | Tests de services, E2E Selenium, DAST OWASP ZAP (parallèle) | test rouge, alerte ZAP « FAIL » |
| 7 | Publication Docker Hub de l'image **testée** ; valeurs Helm de la release par digest | — |
| 8 | Terraform plan (main) ; apply après validation d'un Owner | plan en erreur |
| 9 | `helm upgrade --rollback-on-failure` : staging (develop, auto), prod (main, après validation) | pods non prêts → retour automatique |
| 10 | Smoke tests via le vrai domaine | KO → `helm rollback` |

Accès au cluster : tunnel SSH vers le VPS + jeton du ServiceAccount `jenkins-deployer` (lus dans Vault), factorisé dans `infra/jenkins/cluster.groovy`. Le job **AIPM-Exploitation** regroupe : état, rollback, sauvegarde, rotation des secrets, ingestion, socle du VPS.

## 8. Exploitation

- **Supervision** : kube-prometheus-stack (Prometheus, Alertmanager, Grafana, règles par défaut nœud et Kubernetes) ; métriques HTTP de Traefik ; alertes de plateforme (Vault scellé, Traefik non lu) et alertes AIPM du chart ; tableau **AIPM · Exploitation** dans Grafana (`grafana.<domaine>`).
- **Sauvegardes** : `pg_dump` quotidien (CronJob), snapshots etcd K3s toutes les 12 h, données Vault (raft) sur volume. Copie hors site à ajouter (restic/rclone).
- **Mises à jour** : correctifs OS automatiques ; Dependabot (actions, images, Python, npm, Helm, Terraform) ; K3s et charts de plateforme épinglés dans `group_vars`, montés de version par PR.

## 9. Limites assumées et évolutions

| Limite | Évolution proposée |
|---|---|
| Un seul nœud = point unique de défaillance | Sauvegardes hors site et reconstruction testée ; 2 nœuds K3s supplémentaires si l'école adopte AIPM |
| Vault scellé après redémarrage (2 clés sur 3) | Auto-unseal via un KMS cloud |
| Alertes sans destinataire (Alertmanager) | Choisir un canal (e-mail, Discord, Teams), adresse ou webhook dans Vault |
| L'API n'expose pas de métriques métier | Route `/metrics` côté backend (jetons LLM, refus, confiance) |
| PostgreSQL en StatefulSet simple | Opérateur CloudNativePG (sauvegardes PITR, bascule) |
| Jenkins sur un poste : scan toutes les 5 min | Jenkins dans le cluster ou GitOps (Argo CD) |
| État Terraform local au volume Jenkins | Backend distant chiffré |
| Un ServiceAccount pour tous les pods d'un environnement | Un ServiceAccount et un rôle Vault par composant |
