# AIPM · Frontend (Next.js)

Interface de l'assistant AIPM. Branche : `varese/interfaces-design`, dossier `frontend/`.
Next.js 16 (App Router), React 19, sans autre dépendance. Sortie `standalone` pour l'image Docker (`docker/frontend.Dockerfile`).

## Lancer

```bash
cd frontend
npm install
npm run dev        # http://localhost:3000
npm run build      # production (.next/standalone/server.js)
```

Node 20.9 ou plus.

## Mode démo et API

Par défaut : **mode démo** (réponses d'exemple, aucune donnée envoyée, bandeau visible).

Pour utiliser l'API : copier `.env.example` en `.env.local` et renseigner

```
NEXT_PUBLIC_API_URL=/api
NEXT_PUBLIC_PROJECT_ID=demo
API_URL=http://localhost:8000
```

Le navigateur appelle toujours l'API en **relatif** (`/api/...`), comme l'impose l'image Docker
(`NEXT_PUBLIC_API_URL=/api` fixé au build). `next.config.mjs` réécrit `/api/:path*` vers `API_URL`
(par défaut `http://api:8000`, le service Compose) : en local et en CI, sans Traefik. En production,
Traefik route `/api` vers l'API (à confirmer avec Jalil : préfixe retiré ou non).

Contrat suivi (`docs/CONTRAT_API.md`, v0.1) :

- `POST /api/projects/{projet_id}/ask`
- envoi : `{ "question": "...", "role": "membre" }` (`membre`, `chef_de_projet`, `tuteur`, `admin`)
- réponse : `{ "texte", "citations": [{ "numero", "document", "section" }], "confiance", "etiquette", "refus" }`
- `refus: true` = écran de refus ; le seuil de confiance est appliqué par le backend

Points ouverts : rôle fixé à « membre » tant que la connexion (Entra ID / LTI) n'est pas en place ; le besoin choisi
(planifier, réunion, risques, rapport) n'est pas transmis (pas de champ dans le contrat) ; historique, avis
(`POST /feedback`) et sources (`GET /sources`) restent dans le navigateur en attendant ces routes.

## Structure

```
app/
  layout.jsx, providers.jsx    mise en page, métadonnées, icônes, état global
  login/page.jsx               connexion (compte ECE ou utilisateur externe)
  page.jsx                     accueil « Que voulez-vous gérer aujourd'hui ? »
  c/[id]/page.jsx              conversation
  sources/page.jsx             liste des sources
  globals.css                  charte graphique
components/                    Shell (menu, historique), Composer, Message, FeedbackModal
lib/                           api.js, config.js, data.js, store.jsx, useSend.js, guard.js
public/                        logo, symbole, favicons
```

## À faire

- Connexion réelle : Microsoft Entra ID (compte ECE) et comptes externes
- « Mes sources » réservé à l'administrateur, ajout et remplacement de documents
- Glossaire et aide
- Brancher les routes feedback et sources quand elles existent
