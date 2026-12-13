// Données du back office et de l'espace tuteur.
// Avec l'API : routes /admin/* et /tuteur/* (docs/CONTRAT_API.md v0.2), jeton JWT obligatoire.
// En mode démo : comptes de démonstration gardés dans le navigateur, aucun mot de passe stocké.
// Les statistiques, la file du tuteur et les sources sont dans lib/suivi.js.
import { API_BASE } from "./config";
import { apiFetch, ApiError } from "./session";

const DEMO_KEY = "aipm.demo.backoffice.v1";
const jours = (n) => new Date(Date.now() - n * 86400000).toISOString();

const SEED = {
  users: [
    { id: 1, nom: "Admin Démo", email: "admin@demo.aipm", role: "admin", actif: true, cree_le: jours(30), derniere_connexion: jours(0) },
    { id: 2, nom: "Prof. Martin", email: "tuteur@demo.aipm", role: "tuteur", actif: true, cree_le: jours(28), derniere_connexion: jours(1) },
    { id: 3, nom: "Sponsor Durand", email: "sponsor@demo.aipm", role: "tuteur", actif: true, cree_le: jours(20), derniere_connexion: jours(6) },
    { id: 4, nom: "Chef Démo", email: "chef@demo.aipm", role: "chef_de_projet", actif: true, cree_le: jours(25), derniere_connexion: jours(0) },
    { id: 5, nom: "Membre Un", email: "membre1@demo.aipm", role: "membre", actif: true, cree_le: jours(25), derniere_connexion: jours(2) },
    { id: 6, nom: "Membre Deux", email: "membre2@demo.aipm", role: "membre", actif: true, cree_le: jours(24), derniere_connexion: jours(3) },
    { id: 7, nom: "Membre Trois", email: "membre3@demo.aipm", role: "membre", actif: false, cree_le: jours(24), derniere_connexion: jours(15) },
  ],
  platform: { seuil_confiance: null, message_accueil: "", maintenance: false },
};

function readDemo() {
  try { return { ...structuredClone(SEED), ...JSON.parse(localStorage.getItem(DEMO_KEY) || "{}") }; } catch { return structuredClone(SEED); }
}
function writeDemo(d) {
  try { localStorage.setItem(DEMO_KEY, JSON.stringify({ users: d.users, platform: d.platform })); } catch { /* indisponible */ }
}
const pause = () => new Promise((r) => setTimeout(r, 250));

export async function listUsers() {
  if (API_BASE) return apiFetch("/admin/utilisateurs");
  await pause();
  return readDemo().users.sort((a, b) => a.nom.localeCompare(b.nom));
}

export async function createUser({ nom, email, role, mot_de_passe }) {
  if (API_BASE) return apiFetch("/admin/utilisateurs", { method: "POST", body: { nom, email, role, mot_de_passe } });
  await pause();
  const d = readDemo();
  if (d.users.some((u) => u.email.toLowerCase() === email.toLowerCase())) throw new ApiError(409, "Un compte existe déjà avec cet e-mail");
  // Démo : le mot de passe provisoire n'est pas gardé
  const u = { id: Math.max(0, ...d.users.map((x) => x.id)) + 1, nom, email: email.toLowerCase(), role, actif: true, cree_le: new Date().toISOString(), derniere_connexion: null };
  d.users.push(u);
  writeDemo(d);
  return u;
}

export async function updateUser(id, changes, meId) {
  if (API_BASE) return apiFetch("/admin/utilisateurs/" + id, { method: "PATCH", body: changes });
  await pause();
  const d = readDemo();
  const u = d.users.find((x) => x.id === id);
  if (!u) throw new ApiError(404, "Compte inconnu");
  const removesAdmin = u.role === "admin" && u.actif && ((changes.role && changes.role !== "admin") || changes.actif === false);
  if (removesAdmin && id === meId) throw new ApiError(409, "Vous ne pouvez pas retirer vos propres droits d'admin");
  if (removesAdmin && d.users.filter((x) => x.role === "admin" && x.actif).length <= 1) throw new ApiError(409, "Il doit rester au moins un admin actif");
  const { mot_de_passe, ...rest } = changes; // démo : rien à enregistrer pour le mot de passe
  Object.assign(u, rest);
  writeDemo(d);
  return u;
}

export async function getPlatform() {
  if (API_BASE) return apiFetch("/admin/plateforme");
  await pause();
  return readDemo().platform;
}

export async function savePlatform(p) {
  if (API_BASE) return apiFetch("/admin/plateforme", { method: "PUT", body: p });
  await pause();
  const d = readDemo();
  d.platform = { ...p };
  writeDemo(d);
  return d.platform;
}

// Annonce publique (écran de connexion) : message d'accueil et maintenance.
export async function getAnnouncement() {
  if (API_BASE) {
    try { return await apiFetch("/plateforme"); } catch { return { message_accueil: "", maintenance: false }; }
  }
  const { message_accueil, maintenance } = readDemo().platform;
  return { message_accueil, maintenance };
}
