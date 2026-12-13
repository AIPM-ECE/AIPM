// Jeton de connexion (JWT) et appels authentifiés à l'API.
// Le jeton est gardé dans le navigateur jusqu'à son expiration (2 h par défaut côté API) ;
// jamais de mot de passe stocké.
import { API_BASE } from "./config";

const KEY = "aipm.jeton";

export function getToken() {
  try { return localStorage.getItem(KEY); } catch { return null; }
}
export function setToken(t) {
  try { t ? localStorage.setItem(KEY, t) : localStorage.removeItem(KEY); } catch { /* stockage indisponible */ }
}
// Lit l'expiration inscrite dans le jeton (sans vérifier la signature : c'est le rôle de l'API).
export function tokenExpired(t) {
  try {
    const p = JSON.parse(atob(t.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
    return !p.exp || p.exp * 1000 <= Date.now();
  } catch { return true; }
}

export class ApiError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

export async function apiFetch(path, { method = "GET", body } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const t = getToken();
  if (t) headers.Authorization = "Bearer " + t;
  const res = await fetch(API_BASE + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  if (res.status === 401 && t) {
    setToken(null);
    window.dispatchEvent(new Event("aipm:expire")); // le store déconnecte et renvoie vers /login
  }
  if (!res.ok) {
    let msg = "Erreur du serveur (" + res.status + ")";
    try {
      const d = await res.json();
      if (typeof d.detail === "string") msg = d.detail;
      else if (Array.isArray(d.detail)) msg = "Vérifiez les champs saisis.";
    } catch { /* réponse sans JSON */ }
    throw new ApiError(res.status, msg);
  }
  return res.status === 204 ? null : res.json();
}
