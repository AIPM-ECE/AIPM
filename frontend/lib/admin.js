// Données du back office et de l'espace tuteur.
// Avec l'API : routes /admin/* et /tuteur/* (docs/CONTRAT_API.md v0.2), jeton JWT obligatoire.
// En mode démo : comptes fictifs gardés dans le navigateur, aucun mot de passe stocké.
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
  questions: [
    { id: 1, projet: "AIPM · équipe G2.1", role: "membre", question: "Combien de jours de congé pour l'équipe ?", confiance: 0.42, refus: true, cree_le: jours(0), pouces_bas: 0, commentaires: [] },
    { id: 2, projet: "AIPM · équipe G2.1", role: "chef_de_projet", question: "Comment calculer le SPI au jalon 3 ?", confiance: 0.86, refus: false, cree_le: jours(0), pouces_bas: 1, commentaires: ["La formule citée ne correspond pas au cours."] },
    { id: 3, projet: "AIPM · équipe G2.2", role: "membre", question: "Quels livrables pour la revue sponsor ?", confiance: 0.91, refus: false, cree_le: jours(1), pouces_bas: 0, commentaires: [] },
    { id: 4, projet: "AIPM · équipe G2.2", role: "membre", question: "Donne-moi les réponses du QCM du module 5.", confiance: 0.31, refus: true, cree_le: jours(1), pouces_bas: 0, commentaires: [] },
    { id: 5, projet: "AIPM · équipe G2.1", role: "membre", question: "Faut-il un RACI dans le Project Plan ?", confiance: 0.83, refus: false, cree_le: jours(2), pouces_bas: 1, commentaires: [] },
    { id: 6, projet: "AIPM · équipe G2.3", role: "chef_de_projet", question: "Quel modèle pour le registre des risques ?", confiance: 0.77, refus: true, cree_le: jours(3), pouces_bas: 0, commentaires: [] },
  ],
  sources: [
    { id: 1, titre: "Syllabus GPM_1 v1.0", type: "pdf", etiquette: "Règle ECE", categorie: "cours", version: "1.0", passages: 84, ajoutee_le: jours(12) },
    { id: 2, titre: "Cours GPM1, module 5 : réseau PDM", type: "pdf", etiquette: "Règle ECE", categorie: "cours", version: "1.0", passages: 46, ajoutee_le: jours(12) },
    { id: 3, titre: "Modèle Project Charter + Risk Evaluator", type: "xlsx", etiquette: "Règle ECE", categorie: "modele", version: "2.1", passages: 18, ajoutee_le: jours(9) },
    { id: 4, titre: "Guide pratique de la planification", type: "pdf", etiquette: "Bonne pratique générale", categorie: "pratique", version: "8", passages: 212, ajoutee_le: jours(9) },
  ],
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

export async function getStats(localConvs = []) {
  if (API_BASE) return apiFetch("/admin/statistiques");
  await pause();
  const d = readDemo();
  const utilisateurs = { membre: 0, chef_de_projet: 0, tuteur: 0, admin: 0 };
  d.users.forEach((u) => { utilisateurs[u.role] += 1; });
  const answers = localConvs.flatMap((c) => c.messages.filter((m) => m.role === "agent"));
  return {
    utilisateurs,
    utilisateurs_actifs: d.users.filter((u) => u.actif).length,
    projets: 3,
    questions: d.questions.length + answers.length,
    refus: d.questions.filter((q) => q.refus).length + answers.filter((m) => m.refus).length,
    retours_positifs: 9 + answers.filter((m) => m.fb === "up").length,
    retours_negatifs: d.questions.reduce((n, q) => n + q.pouces_bas, 0) + answers.filter((m) => m.fb === "down").length,
  };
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

export async function listSources() {
  if (API_BASE) return apiFetch("/admin/sources");
  await pause();
  return readDemo().sources;
}

export async function tutorQuestions({ refus = false, avis_negatif = false } = {}) {
  if (API_BASE) return apiFetch(`/tuteur/questions?refus=${refus}&avis_negatif=${avis_negatif}&limite=100`);
  await pause();
  return readDemo().questions.filter((q) => (q.refus || !refus) && (q.pouces_bas || !avis_negatif));
}
