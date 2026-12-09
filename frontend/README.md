# frontend/ : interface web (Next.js)

**Responsable** : Varèse · branche `varese/interfaces-design`

## Ce qui va ici

- L'application Next.js (React) : liste des projets, chat par projet, panneau des sources, tableau de bord, vue sponsor.
- Les couleurs et polices de la charte graphique AIPM (Montserrat, Inter ; bleu #014FBB, turquoise #13BCA8).

## Avec le reste du dépôt

- L'interface appelle l'API selon [docs/CONTRAT_API.md](../docs/CONTRAT_API.md). Pas besoin d'attendre le back-end : on peut coder avec les exemples de réponse du contrat.
- Une réponse avec `"refus": true` s'affiche autrement qu'une réponse normale (renvoi vers le tuteur).
- Chaque réponse affiche son étiquette en toutes lettres (« Règle ECE » ou « Bonne pratique générale »), jamais la couleur seule.
- L'adresse de l'API se règle par une variable d'environnement, par exemple `NEXT_PUBLIC_API_URL=http://localhost:8000`.

## Démarrer

```bash
cd frontend
npx create-next-app@latest . --typescript --app
npm run dev
```
