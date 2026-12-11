"use client";
// Pièces jointes : limites, lecture côté navigateur, charge utile envoyée à l'API.
// Rien n'est stocké durablement : l'historique garde seulement le nom, le type et la taille.
export const MAX_FILES = 3;
export const MAX_BYTES = 5 * 1024 * 1024; // 5 Mo par fichier
export const ACCEPT = "image/*,.pdf,.txt,.md,.csv,.docx";

const TEXT_EXT = /\.(txt|md|csv)$/i;
const OK_EXT = /\.(pdf|txt|md|csv|docx)$/i;

export const isImage = (f) => (f.type || "").startsWith("image/");
export const isText = (f) => (f.type || "").startsWith("text/") || TEXT_EXT.test(f.name);

// Renvoie un message d'erreur, ou null si le fichier est accepté.
export function checkFile(f) {
  if (!isImage(f) && !OK_EXT.test(f.name)) return "Format non pris en charge : " + f.name + " (images, PDF, TXT, MD, CSV, DOCX).";
  if (f.size > MAX_BYTES) return f.name + " dépasse 5 Mo.";
  return null;
}

const readAs = (f, how) =>
  new Promise((res, rej) => {
    const r = new FileReader();
    r.onload = () => res(r.result);
    r.onerror = () => rej(r.error);
    r[how](f);
  });

// Charge utile : texte lu pour les fichiers texte, contenu en base64 pour le reste.
export async function toPayload(f) {
  const base = { nom: f.name, type: f.type || "application/octet-stream", taille: f.size };
  if (isText(f)) return { ...base, texte: String(await readAs(f, "readAsText")).slice(0, 20000) };
  const url = String(await readAs(f, "readAsDataURL"));
  return { ...base, contenu_base64: url.slice(url.indexOf(",") + 1) };
}

export const meta = (f) => ({ nom: f.name, type: f.type || "", taille: f.size });
export const fmtSize = (n) => (n < 1024 * 1024 ? Math.max(1, Math.round(n / 1024)) + " Ko" : (n / 1048576).toFixed(1) + " Mo");
