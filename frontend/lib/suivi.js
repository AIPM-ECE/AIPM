// Tableaux de bord, file du tuteur, sources et aide.
// Avec l'API : chiffres réels (routes /tableau-de-bord, /tuteur/*, /sources, /aide/reponses).
// En mode démo : rien d'inventé. Tout est calculé à partir des vraies conversations
// enregistrées dans ce navigateur (questions, refus, avis).
import { API_BASE } from "./config";
import { apiFetch, ApiError, getToken } from "./session";
import { SOURCES } from "./data";

export const ACTIONS = {
  repondu: { label: "Réponse publiée", verbe: "Publier une réponse", desc: "Votre réponse apparaît dans l'aide, sans nom.", tone: "ok" },
  source_manquante: { label: "Source à ajouter", verbe: "Signaler une source manquante", desc: "Signalé à l'admin : le document manque.", tone: "warn" },
  hors_cadre: { label: "Refus justifié", verbe: "Confirmer le refus", desc: "La question sort du cadre du cours.", tone: "mute" },
};
export const FORMATS = [".docx", ".pdf", ".txt", ".xlsx"]; // ceux de l'ingestion

const TRAIT_KEY = "aipm.demo.traitements.v1";
const SRC_KEY = "aipm.demo.sources.v1";
const read = (k, d) => { try { return JSON.parse(localStorage.getItem(k) || "null") ?? d; } catch { return d; } };
const write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* indisponible */ } };

// ---------- Questions locales (mode démo) ----------

// Une ligne par réponse de l'agent : la question qui la précède, le résultat, l'avis.
export function localLines(convs, role = "membre") {
  const t = read(TRAIT_KEY, {});
  const out = [];
  for (const c of convs) {
    c.messages.forEach((m, i) => {
      if (m.role !== "agent") return;
      const q = c.messages[i - 1];
      const id = `${c.id}.${i}`;
      out.push({
        id, conv: c.id, index: i, projet: "Mon espace", role,
        question: q?.text || "(pièce jointe)",
        reponse: m.texte || "", citations: m.citations || [],
        refus: !!m.refus, confiance: m.confiance ?? 0,
        cree_le: new Date(m.ts || c.ts).toISOString(),
        pouces_haut: m.fb === "up" ? 1 : 0, pouces_bas: m.fb === "down" ? 1 : 0,
        commentaires: m.fb === "down" && m.fbComment ? [m.fbComment] : [],
        traite_le: t[id]?.traite_le || null, action: t[id]?.action || null, note_tuteur: t[id]?.note || null,
      });
    });
  }
  return out;
}

const day = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
const pct = (a, b) => (b ? Math.round((1000 * a) / b) / 10 : null);

// Même calcul que backend/aipm_backend/suivi.py (calculer_tableau).
export function computeDashboard(lines, now = new Date(), total = lines.length) {
  const debut = day(now), j7 = new Date(now - 7 * 864e5), j14 = new Date(now - 14 * 864e5);
  const at = (l) => new Date(l.cree_le);
  const semaine = lines.filter((l) => at(l) >= j7);
  const avant = lines.filter((l) => at(l) >= j14 && at(l) < j7);
  const auj = lines.filter((l) => at(l) >= debut);
  const rep = semaine.filter((l) => !l.refus);
  const par_jour = [];
  for (let i = 13; i >= 0; i--) {
    const d = new Date(debut - i * 864e5), key = d.toISOString().slice(0, 10);
    const du = lines.filter((l) => day(at(l)).getTime() === d.getTime());
    par_jour.push({ jour: key, questions: du.length, refus: du.filter((l) => l.refus).length });
  }
  const heures = Array(24).fill(0);
  auj.forEach((l) => { heures[at(l).getHours()] += 1; });
  const cites = {};
  semaine.forEach((l) => l.citations.forEach((c) => { if (c.document) cites[c.document] = (cites[c.document] || 0) + 1; }));
  const roles = {};
  semaine.forEach((l) => { roles[l.role] = (roles[l.role] || 0) + 1; });
  const haut = lines.reduce((n, l) => n + l.pouces_haut, 0), bas = lines.reduce((n, l) => n + l.pouces_bas, 0);
  return {
    genere_le: now.toISOString(),
    questions_total: total, questions_aujourdhui: auj.length, questions_7j: semaine.length,
    evolution_7j: avant.length ? Math.round((1000 * (semaine.length - avant.length)) / avant.length) / 10 : null,
    taux_refus_7j: pct(semaine.filter((l) => l.refus).length, semaine.length),
    confiance_moyenne_7j: rep.length ? Math.round((1000 * rep.reduce((n, l) => n + l.confiance, 0)) / rep.length) / 10 : null,
    satisfaction: pct(haut, haut + bas), avis_positifs: haut, avis_negatifs: bas,
    refus_a_traiter: lines.filter((l) => l.refus && !l.traite_le).length,
    avis_a_traiter: lines.filter((l) => l.pouces_bas && !l.traite_le).length,
    par_jour, par_role_7j: roles, par_heure_aujourdhui: heures,
    sources_citees: Object.entries(cites).sort((a, b) => b[1] - a[1]).slice(0, 6).map(([document, citations]) => ({ document, citations })),
    activite: [...lines].sort((a, b) => at(b) - at(a)).slice(0, 8),
  };
}

// ---------- Tableau de bord ----------

export async function getDashboard({ convs = [], user, users = null } = {}) {
  if (API_BASE) return apiFetch("/tableau-de-bord");
  const t = computeDashboard(localLines(convs, user?.role));
  if (users) {
    const comptes = { membre: 0, chef_de_projet: 0, tuteur: 0, admin: 0 };
    users.forEach((u) => { comptes[u.role] += 1; });
    const j7 = Date.now() - 7 * 864e5;
    Object.assign(t, {
      comptes, projets: 1,
      connectes_7j: users.filter((u) => u.derniere_connexion && new Date(u.derniere_connexion) >= j7).length,
      sources: demoSources().length, passages: null,
    });
  }
  return t;
}

// ---------- File du tuteur ----------

export async function tutorQueue(vue, convs = []) {
  if (API_BASE) return apiFetch(`/tuteur/file?vue=${vue}&limite=100`);
  const lines = localLines(convs).sort((a, b) => new Date(b.cree_le) - new Date(a.cree_le));
  if (vue === "refus") return lines.filter((l) => l.refus && !l.traite_le);
  if (vue === "avis") return lines.filter((l) => l.pouces_bas && !l.traite_le);
  if (vue === "traitees") return lines.filter((l) => l.traite_le);
  return lines;
}

export async function questionDetail(id, convs = []) {
  if (API_BASE) return apiFetch(`/tuteur/questions/${id}`);
  const l = localLines(convs).find((x) => x.id === id);
  if (!l) throw new ApiError(404, "Question inconnue");
  return { ...l, avis: l.pouces_bas ? [{ pouce: -1, commentaire: l.commentaires[0] || null }] : l.pouces_haut ? [{ pouce: 1, commentaire: null }] : [] };
}

export async function treatQuestion(id, action, note, convs = []) {
  if (API_BASE) return apiFetch(`/tuteur/questions/${id}/traiter`, { method: "POST", body: { action, note: note || null } });
  if (action === "repondu" && !(note || "").trim()) throw new ApiError(422, "Écrivez la réponse à publier");
  const t = read(TRAIT_KEY, {});
  if (action) t[id] = { action, note: (note || "").trim() || null, traite_le: new Date().toISOString() };
  else delete t[id];
  write(TRAIT_KEY, t);
  return questionDetail(id, convs);
}

// Réponses publiées par les tuteurs (page Aide)
export async function tutorAnswers(convs = []) {
  if (API_BASE) return apiFetch("/aide/reponses");
  return localLines(convs)
    .filter((l) => l.action === "repondu" && l.note_tuteur)
    .map((l) => ({ id: l.id, question: l.question, reponse: l.note_tuteur, traite_le: l.traite_le }));
}

// ---------- Sources ----------

function demoSources() {
  const ajoutees = read(SRC_KEY, []);
  return [
    ...SOURCES.map((s, i) => ({
      id: i + 1, ref: s.id, titre: s.doc, type: "pdf", version: s.version,
      etiquette: s.label === "ECE" ? "Règle ECE" : "Bonne pratique générale",
      categorie: s.doc.startsWith("Modèles") ? "modele" : s.doc.startsWith("Consignes") ? "consigne" : "cours",
      statut: s.status, passages: null, ajoutee_le: null,
    })),
    ...ajoutees,
  ];
}

export async function listSources() {
  if (API_BASE) return apiFetch("/sources");
  return { formats: FORMATS, sources: demoSources() };
}

export async function readSource(id) {
  if (API_BASE) return apiFetch(`/sources/${id}`);
  const s = demoSources().find((x) => String(x.id) === String(id));
  if (!s) throw new ApiError(404, "Source inconnue");
  return { ...s, passages: [], demo: true };
}

// Envoi d'un fichier (multipart) : la vérification du format est refaite par l'API.
export async function uploadSource(file, { titre, etiquette, categorie }) {
  const ext = "." + (file.name.split(".").pop() || "").toLowerCase();
  if (!FORMATS.includes(ext)) throw new ApiError(415, "Format non pris en charge : " + FORMATS.join(", "));
  if (file.size > 20 * 1024 * 1024) throw new ApiError(413, "Fichier trop lourd (20 Mo au plus)");
  if (!API_BASE) {
    const list = read(SRC_KEY, []);
    const t = (titre || "").trim() || file.name.replace(/\.[^.]+$/, "").replace(/_/g, " ");
    list.push({ id: 1000 + list.length, titre: t, type: ext.slice(1), version: "1.0", etiquette, categorie, statut: "Ajoutée (démo, non indexée)", passages: null, ajoutee_le: new Date().toISOString() });
    write(SRC_KEY, list);
    return { statut: "ajouté", titre: t };
  }
  const form = new FormData();
  form.append("fichier", file);
  form.append("titre", titre || "");
  form.append("etiquette", etiquette);
  form.append("categorie", categorie);
  const r = await fetch(API_BASE + "/admin/sources", {
    method: "POST", body: form, headers: { Authorization: "Bearer " + getToken() },
  });
  const corps = await r.json().catch(() => ({}));
  if (!r.ok) throw new ApiError(r.status, typeof corps.detail === "string" ? corps.detail : "Envoi refusé");
  return corps;
}

export async function deleteSource(id) {
  if (API_BASE) return apiFetch(`/admin/sources/${id}`, { method: "DELETE" });
  write(SRC_KEY, read(SRC_KEY, []).filter((s) => s.id !== id));
}
