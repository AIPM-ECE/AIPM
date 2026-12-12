// Accès à l'agent, selon le contrat docs/CONTRAT_API.md (v0.1) du dépôt AIPM-ECE.
//
//  POST {NEXT_PUBLIC_API_URL}/projects/{projet_id}/ask
//    envoi   : { question, role, pieces_jointes? }   role = membre | chef_de_projet | tuteur | admin
//              pieces_jointes (proposition, à ajouter au contrat) :
//              [{ nom, type, taille, texte? | contenu_base64? }]
//    réponse : { texte, citations:[{numero, document, section}], confiance, etiquette, refus }
//              etiquette = "Règle ECE" | "Bonne pratique générale" (null si refus)
//
//  Sans NEXT_PUBLIC_API_URL : mode démo (mots-clés sur DEMO_KB, aucun réseau, pièces jointes non lues).
import { API_BASE, PROJECT_ID, DEMO_THRESHOLD } from "./config";
import { DEMO_KB } from "./data";
import { apiFetch } from "./session";

const REFUS_PAR_DEFAUT =
  "Je n'ai pas trouvé de source fiable pour répondre. Je préfère ne pas inventer : posez la question à votre tuteur.";

// Avis anonyme sur une réponse (pouce : 1 ou -1). Mode démo : rien n'est envoyé.
export async function sendFeedback(messageId, pouce, commentaire = "") {
  if (!API_BASE || !messageId) return;
  await apiFetch("/feedback", { method: "POST", body: { message_id: messageId, pouce, commentaire: commentaire || null } });
}

export async function askAgent(question, role = "membre", pieces = []) {
  if (API_BASE) {
    const body = { question, role };
    if (pieces.length) body.pieces_jointes = pieces;
    // Le jeton est joint par apiFetch : connecté, l'API prend le rôle du compte, pas celui-ci
    const d = await apiFetch(`/projects/${encodeURIComponent(PROJECT_ID)}/ask`, { method: "POST", body });
    return {
      refus: !!d.refus,
      texte: d.texte || (d.refus ? REFUS_PAR_DEFAUT : ""),
      etiquette: d.etiquette ?? null,
      confiance: typeof d.confiance === "number" ? d.confiance : null,
      citations: Array.isArray(d.citations) ? d.citations : [],
      message_id: d.message_id ?? null, // pour noter la réponse (POST /feedback)
    };
  }
  await new Promise((r) => setTimeout(r, 700));
  const note = pieces.length
    ? "Mode démo : " + pieces.map((p) => "« " + p.nom + " »").join(", ") + " bien reçu(s), mais non analysé(s). La lecture des pièces jointes se fera avec l'agent réel."
    : "";
  const q = question.toLowerCase();
  const hit = DEMO_KB.find((k) => k.keys.some((w) => q.includes(w)));
  if (!hit || hit.confidence < DEMO_THRESHOLD)
    return { refus: true, texte: note ? note : REFUS_PAR_DEFAUT, etiquette: null, confiance: null, citations: [] };
  return {
    refus: false,
    texte: hit.answer + (note ? "\n\n" + note : ""),
    etiquette: hit.label === "Pratique" ? "Bonne pratique générale" : "Règle ECE",
    confiance: hit.confidence,
    citations: hit.sources.map((s, i) => ({ numero: i + 1, document: s.title, section: s.id })),
  };
}
