# Guide GitHub de l'organisation AIPM-ECE

Ce guide explique comment l'équipe travaille sur GitHub : qui a quels droits, quelle branche utiliser, comment proposer son travail et ce qu'il ne faut jamais faire. À lire une fois en entier, puis à garder sous la main.

---

## 1. L'organisation en bref

| Élément | Valeur |
|---------|--------|
| Organisation | [github.com/AIPM-ECE](https://github.com/AIPM-ECE) |
| Dépôt principal | [github.com/AIPM-ECE/AIPM](https://github.com/AIPM-ECE/AIPM) (**public**) |
| Équipe | `equipe-dev`, avec le droit d'écriture (Write) sur le dépôt |

Le dépôt est **public** : tout le monde peut lire le code. C'est ce qui permet à GitHub d'appliquer gratuitement les protections de branches. En contrepartie, **aucun secret ne doit jamais y être poussé** (voir la section 7).

## 2. Qui a quels droits

| Membre | Compte GitHub | Rôle |
|--------|---------------|------|
| Abdoul Jalil DIABY | `DAJBINARY` | Owner (admin de l'organisation) |
| Elfried KINZOUN | `elfried96` | Owner (admin de l'organisation) |
| Doriane Jessica ZOMAHOUN | `jessdori-code` | Membre, équipe `equipe-dev` (Write) |
| Omar KESSENTINI | `OmarK932` | Membre, équipe `equipe-dev` (Write) |
| Varèse KAMKAN | `Varese-Ng` | Membre, équipe `equipe-dev` (Write) |

- **Owner** : gère l'organisation, les membres, les paramètres du dépôt, les secrets et les règles.
- **Write** : peut créer des branches, pousser du code sur sa branche, ouvrir et relire des pull requests.

### Première connexion : accepter l'invitation

1. Ouvre le mail d'invitation de GitHub, ou va sur [github.com/AIPM-ECE](https://github.com/AIPM-ECE).
2. Clique sur **Join AIPM-ECE**.
3. Vérifie que tu vois le dépôt AIPM et ta branche.

Si tu as aussi reçu une invitation directe au dépôt AIPM (envoyée avant la création de l'organisation), tu peux l'accepter ou l'ignorer : elle donne le même accès.

## 3. Les branches

```
main      ← version livrable (soutenance, démo sponsor)
  └── develop   ← intégration de l'équipe
        ├── omar/integration-boostcamp
        ├── jalil/devops-vps
        ├── elfried/deepseek-modele-reponse
        ├── varese/interfaces-design
        └── jessica/tests-integration
```

| Branche | Responsable | Contenu |
|---------|-------------|---------|
| `main` | Owners | Version stable et livrable uniquement |
| `develop` | Toute l'équipe | Intégration du travail de chacun |
| `omar/integration-boostcamp` | Omar | Modèle d'intégration au format Boostcamp |
| `jalil/devops-vps` | Jalil | Architecture DevOps, VPS, espace de travail collaboratif |
| `elfried/deepseek-modele-reponse` | Elfried | Intégration de DeepSeek et modèle de réponse |
| `varese/interfaces-design` | Varèse | Interfaces et design |
| `jessica/tests-integration` | Jessica | Environnement de test et d'intégration |

Pour une tâche précise, tu peux aussi créer une sous-branche depuis `develop`, par exemple `varese/page-connexion` ou `elfried/seuil-confiance`. Préfixe-la toujours par ton prénom.

## 4. Les règles de protection

La règle **« Protection main et develop »** est active sur `main` et `develop`. GitHub l'applique automatiquement :

- **Pas de push direct** : tout changement passe par une pull request.
- **1 approbation obligatoire** : un autre membre doit relire et approuver avant la fusion.
- **Pas de force push** : `git push --force` est refusé.
- **Pas de suppression** : ces deux branches ne peuvent pas être supprimées.

Les Owners peuvent passer outre en cas d'urgence, **mais uniquement depuis une pull request**. Ça doit rester exceptionnel.

## 5. Le cycle de travail, étape par étape

### Une seule fois : récupérer le projet

```bash
git clone https://github.com/AIPM-ECE/AIPM.git
cd AIPM
git config user.name "Prénom Nom"
git config user.email "ton.email@edu.ece.fr"
```

### Chaque jour : partir d'une base à jour

```bash
git checkout develop
git pull origin develop
git checkout varese/interfaces-design     # ← ta branche
git merge develop                         # récupère le travail des autres
```

### Travailler et enregistrer

```bash
git status                                # voir ce qui a changé
git add frontend/app/login/page.tsx       # ajouter des fichiers précis
git commit -m "feat(frontend): page de connexion ECE"
git push origin varese/interfaces-design
```

Fais des commits petits et fréquents, et pousse au moins une fois par jour, pour ne rien perdre si ton ordinateur lâche.

### Proposer son travail : la pull request

1. Sur GitHub, clique sur **Compare & pull request**, ou va dans **Pull requests → New pull request**.
2. **Base : `develop`** ← **Compare : ta branche**. Ne vise jamais `main` directement.
3. Donne un titre clair, par exemple « Page de connexion ECE ».
4. Dans la description, explique ce qui change, comment tester, et ajoute une capture d'écran si c'est visuel.
5. Dans **Reviewers**, choisis un membre de l'équipe.
6. Une fois la PR approuvée, clique sur **Squash and merge**.

### Relire la pull request d'un camarade

1. Ouvre l'onglet **Files changed** et lis les modifications.
2. Commente directement sur les lignes concernées si besoin.
3. Clique sur **Review changes** puis choisis **Approve**, **Comment** ou **Request changes**.

Relis dans la journée : une PR qui attend bloque le camarade.

### De `develop` vers `main`

Quand `develop` est stable (avant le Hackathon, une démo ou la soutenance), un Owner ouvre une PR **`develop` → `main`**. Elle doit être approuvée par un autre membre, et les tests doivent passer.

## 6. Conventions

### Messages de commit

Format : `type(zone): description courte`

| Type | Usage | Exemple |
|------|-------|---------|
| `feat` | Nouvelle fonctionnalité | `feat(agents): seuil de confiance F5` |
| `fix` | Correction de bug | `fix(backend): erreur 500 sur /ask` |
| `docs` | Documentation | `docs: guide d'installation du VPS` |
| `test` | Tests | `test(eval): 10 questions hors périmètre` |
| `chore` | Configuration, outils | `chore(infra): ajout de pgvector au compose` |
| `style` | Mise en forme, design | `style(frontend): couleurs ECE` |

Zones : `frontend`, `backend`, `agents`, `ingestion`, `integration`, `eval`, `infra`, `docs`.

### Où mettre son code

| Dossier | Responsable principal |
|---------|-----------------------|
| `frontend/` | Varèse |
| `backend/`, `agents/`, `ingestion/` | Elfried |
| `infra/`, `.github/workflows/` | Jalil |
| `eval/` et tests | Jessica |
| `integration/` (Moodle, LTI, format Boostcamp) | Omar |

Chacun peut contribuer partout, mais prévenez le responsable du dossier pour éviter les conflits.

## 7. Secrets : ce qu'il ne faut JAMAIS pousser

Le dépôt est public. Un secret poussé, même supprimé une minute après, reste visible dans l'historique et peut être récupéré par des robots qui scannent GitHub en permanence.

**Ne jamais commiter :**
- la clé API DeepSeek, ou toute autre clé API ;
- les identifiants Entra ID (client secret), les mots de passe de base de données et les clés SSH du VPS ;
- le fichier `.env` ;
- les documents confidentiels du sponsor ou des données personnelles d'étudiants.

**À la place :**
- **en local**, les secrets vont dans `.env`, qui figure dans le `.gitignore`. On partage un `.env.example` avec des valeurs vides ;
- **pour GitHub Actions**, un Owner ajoute le secret dans *Settings → Secrets and variables → Actions* ;
- **entre membres**, les clés se partagent par message privé, jamais sur GitHub.

**Si un secret a été poussé par erreur :** préviens immédiatement Jalil ou Elfried, et **révoque la clé chez le fournisseur** (DeepSeek, Microsoft…). Supprimer le fichier ne suffit pas.

## 8. Résoudre un conflit de fusion

Un conflit arrive quand deux personnes ont modifié les mêmes lignes.

```bash
git checkout ta-branche
git merge develop
# Git signale les fichiers en conflit : ouvre-les.
# Choisis entre les blocs <<<<<<< / ======= / >>>>>>> puis supprime ces marqueurs.
git add fichier-corrige
git commit
git push
```

VS Code propose des boutons « Accept Current / Accept Incoming / Accept Both » qui simplifient beaucoup la résolution. En cas de doute, demande à la personne qui a écrit l'autre version.

## 9. Aide-mémoire

| Je veux… | Commande |
|----------|----------|
| Voir sur quelle branche je suis | `git branch` |
| Changer de branche | `git checkout nom-branche` |
| Créer une sous-branche depuis develop | `git checkout develop && git pull && git checkout -b prenom/tache` |
| Voir mes modifications | `git status` puis `git diff` |
| Annuler les modifications d'un fichier | `git restore fichier` |
| Mettre mon travail de côté | `git stash` puis `git stash pop` |
| Voir l'historique | `git log --oneline --graph` |

## 10. Qui contacter

| Sujet | Contact |
|-------|---------|
| Accès, droits, organisation GitHub | Jalil ou Elfried (Owners) |
| VPS, Docker, CI/CD | Jalil |
| DeepSeek, agents, modèle de réponse, ingestion et RAG | Elfried |
| Interfaces, design | Varèse |
| Tests, environnement d'intégration | Jessica |
| Format et intégration Boostcamp | Omar |
