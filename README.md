# AIPM – Assistant IA de gestion de projet de l'ECE

AIPM est un **espace de gestion de projet complet, guidé par l'IA**, conçu pour les étudiants de l'ECE. Chaque conversation correspond à un projet. L'assistant répond **uniquement à partir de sources validées** (cours, modèles, Boostcamp, PMBOK, règles ECE), **cite ses sources** et indique s'il s'agit d'une « Règle ECE » ou d'une « Bonne pratique générale ». Sous un seuil de confiance, il dit qu'il ne sait pas et oriente vers le tuteur plutôt que d'inventer.

> Projet académique · Groupe M1 PBP G2.1 · ECE · Sponsor : M. Mark Gray

---

## Le problème

Les bons conseils de gestion de projet existent, mais ils sont dispersés entre les cours, Boostcamp, les modèles et le PMBOK. Les IA grand public répondent vite, mais elles ignorent les règles de l'ECE et peuvent se tromper avec assurance.

## Fonctionnalités indispensables (Must)

| ID | Fonctionnalité | Ce qu'elle fait |
|----|----------------|-----------------|
| F1 | Questions-réponses sourcées | Répond à partir des sources approuvées, en citant le document et la section |
| F2 | Distinction école / pratique | Étiquette chaque réponse : « Règle ECE » ou « Bonne pratique générale » |
| F3 | Rôles et profils | Membre, chef de projet, tuteur, admin : droits et réponses adaptés |
| F4 | Glossaire ECE | Termes, noms de modèles et sigles ajoutés à chaque requête |
| F5 | Seuil de confiance | Sous le seuil, l'agent dit qu'il ne sait pas et renvoie vers le tuteur |
| F7 | Gestion des sources | Ajout, mise à jour, retrait, avec version et date ; réindexation automatique |
| F8 | Retour d'information | Pouce haut ou bas, commentaire, réponse corrigée par le tuteur |

**Ce qui nous distingue :**
- des espaces projet avec rôles et profils ;
- des artefacts vivants (charte, WBS, Gantt, RACI, registre des risques) mis à jour par la conversation ;
- un contrôle du livrable avant dépôt (rubriques, nommage, consignes Boostcamp) ;
- un moteur de pilotage : chemin critique, SPI et CPI, scénarios « et si » ;
- des agents spécialisés : planning, risques, réunions, conformité ECE.

## Architecture

```
Rôles          Membre · Chef de projet · Tuteur/sponsor · Admin pédagogique
                                   │
Interface      Application web (Next.js) · Connexion ECE (Entra ID) · API (FastAPI)
                                   │
Services       Espaces projet · Orchestrateur d'agents · Artefacts vivants
               Moteur de pilotage · Contrôle des livrables · Échéances et alertes
                                   │
IA             Ingestion des sources · Recherche RAG · Garde-fous · LLM (DeepSeek)
                                   │
Données        PostgreSQL · pgvector · MinIO (S3) · Journal et RGPD
                                   │
Qualité        Évaluation continue (60 questions) · GitHub Actions (CI/CD)
                                   │
Exploitation   Kubernetes (K3s) · Vault · Prometheus · Grafana
```

**Le parcours d'une question en 6 étapes :**
1. la question est posée dans un projet ;
2. le rôle de l'utilisateur et le glossaire ECE sont ajoutés ;
3. les passages les plus proches sont recherchés, filtrés par rôle et par projet ;
4. le seuil de confiance est vérifié ;
5. un agent spécialisé traite la demande ;
6. la réponse arrive avec ses citations, et les artefacts du projet sont mis à jour.

## Technologies

| Brique | Choix |
|--------|-------|
| Interface et API | Next.js (React) · FastAPI, REST et WebSocket |
| Connexion et rôles | Compte Microsoft ECE (Entra ID, OAuth2) · droits par projet (RBAC) |
| Agents et RAG | Python 3.12 (uv) · multilingual-e5-base · PyMuPDF · python-docx |
| Données | PostgreSQL + pgvector · fichiers sur MinIO |
| LLM | API DeepSeek, température 0, budget plafonné |
| Qualité et déploiement | pytest (60 questions) · GitHub Actions (CI/CD) · CodeQL · Trivy · OWASP ZAP · Selenium |
| Exploitation | Kubernetes (K3s) sur VPS · Helm · Traefik · cert-manager · Vault · Terraform · Ansible · Prometheus/Grafana · GitHub Container Registry |

## Mesure de la qualité

Le jeu de test compte **60 questions** : 50 questions de gestion de projet et 10 questions hors périmètre. Chacune a sa réponse de référence et ses sources attendues. Il est rejoué automatiquement à chaque version.

## Structure du dépôt (prévue)

```
AIPM/
├── frontend/          → Next.js (React)
├── backend/           → FastAPI, authentification Entra ID, REST + WebSocket
├── agents/            → orchestrateur, RAG, garde-fous, modèle de réponse
├── ingestion/         → découpage et indexation des sources
├── integration/       → Moodle (base de Boostcamp), LTI 1.3, format Boostcamp
├── eval/              → jeu de test des 60 questions (pytest)
├── infra/             → Helm (K3s), Ansible, Terraform, scripts, Compose de test (exploitation)
├── docker/            → Dockerfiles optimisés (multi-stage, non-root, sans secret)
├── tests/             → tests de services, E2E Selenium, règles DAST
├── docs/              → documentation de l'équipe
└── .github/workflows/ → CI, livraison (CD), exploitation
```

## Démarrage rapide

Back-end Python, géré avec [uv](https://docs.astral.sh/uv/) (jamais `pip` ni `requirements.txt`) :

```bash
uv sync                                          # installe agents, backend et ingestion
uv run pytest                                    # lance les tests
uv run uvicorn aipm_backend.main:app --reload    # API sur http://localhost:8000/docs
```

Le contrat des routes est dans [docs/CONTRAT_API.md](docs/CONTRAT_API.md).

Avec Docker Desktop (mêmes images que la production, secrets locaux générés au démarrage) :

```bash
git clone https://github.com/AIPM-ECE/AIPM.git
cd AIPM/infra/compose
docker compose --env-file local.env -f compose.yaml -f compose.build.yaml up --build --wait
# API : http://localhost:8000/docs
```

Exploitation, CI/CD et déploiement : [infra/README.md](infra/README.md), [docs/ARCHITECTURE_DEVOPS.md](docs/ARCHITECTURE_DEVOPS.md), [docs/EXPLOITATION.md](docs/EXPLOITATION.md).

## Contribuer

Personne ne pousse directement sur `main` ou `develop` : tout passe par une **pull request** relue par un autre membre.

```
main      ← version livrable (soutenance, démo sponsor)
  └── develop   ← intégration de l'équipe
        ├── omar/integration-boostcamp
        ├── jalil/devops-vps
        ├── elfried/deepseek-modele-reponse
        ├── varese/interfaces-design
        └── jessica/tests-integration
```

Le guide complet (installation, commandes Git, règles, secrets) se trouve dans [docs/GUIDE_GITHUB_ORGANISATION.md](docs/GUIDE_GITHUB_ORGANISATION.md).

## Feuille de route jusqu'au Hackathon

| Période | Objectif |
|---------|----------|
| Semaine du 08/12 | Espaces projet, rôles, endpoint `/ask` |
| Semaine du 14/12 | Livrables, artefacts |
| 16 et 17/12 | Tests et documentation |
| 18/12 | Hackathon |

## Équipe

| Membre | Responsabilité | Branche |
|--------|----------------|---------|
| Elfried KINZOUN | Chef de projet · DeepSeek et modèle de réponse | `elfried/deepseek-modele-reponse` |
| Abdoul Jalil DIABY | Architecture DevOps, VPS, espace de travail collaboratif | `jalil/devops-vps` |
| Omar KESSENTINI | Modèle d'intégration au format Boostcamp | `omar/integration-boostcamp` |
| Varèse KAMKAN | Interfaces et design | `varese/interfaces-design` |
| Doriane Jessica ZOMAHOUN | Environnement de test et d'intégration | `jessica/tests-integration` |

## Licence

Projet académique réalisé dans le cadre du cours PBP à l'ECE Paris.

## Prototype Mêtis (`metis/`)

`metis/` contient Mêtis, le prototype Streamlit du groupe G2.5 qui réunit les briques de ce dépôt
(tableau de bord), de PMA_Project (Gantt, risques, rapport Word) et d'aipm-rag (connecteur Jira).
Il tourne seul, en local, avec Ollama (Hermes 3) et ne touche pas au backend ni au frontend :
démarrage du projet, étude de faisabilité par 5 agents, puis gestion de projet (plan, charte, Gantt,
WBS, Jira, Slack, Google Agenda) et un assistant de questions avec sources.

Lancement et tests : voir [`metis/README.md`](metis/README.md)
(depuis `metis/` : `pip install -r requirements.txt`, puis `streamlit run app_agents.py`).
