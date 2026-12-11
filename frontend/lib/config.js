// Vide = mode démo (réponses d'exemple, aucune donnée envoyée).
// En production l'image Docker fixe NEXT_PUBLIC_API_URL=/api (voir docker/frontend.Dockerfile).
export const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/$/, "");
// Espace projet interrogé : POST {API_BASE}/projects/{PROJECT_ID}/ask (contrat docs/CONTRAT_API.md).
export const PROJECT_ID = process.env.NEXT_PUBLIC_PROJECT_ID || "demo";
// Seuil utilisé uniquement en mode démo ; en mode réel c'est le backend qui décide du refus.
export const DEMO_THRESHOLD = 0.6;
