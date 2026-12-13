// Connexion avec le compte ECE (Microsoft Entra ID), flux OpenID Connect sans dépendance :
// 1. on envoie vers Microsoft avec un `state` et un `nonce` aléatoires (gardés pour l'onglet) ;
// 2. Microsoft revient sur /login/entra avec un id_token dans l'ancre de l'URL ;
// 3. l'API vérifie l'id_token (signature, application, nonce) et renvoie un jeton AIPM.
// Dans l'inscription d'application Entra : plateforme « Application monopage » ou « Web »
// avec l'URI de redirection https://<site>/login/entra et « Jetons d'ID » activés.
import { API_BASE } from "./config";
import { apiFetch } from "./session";

const KEY = "aipm.entra";
const alea = () => Array.from(crypto.getRandomValues(new Uint8Array(24)), (b) => b.toString(16).padStart(2, "0")).join("");

export async function entraConfig() {
  if (!API_BASE) return { actif: false };
  try { return await apiFetch("/auth/entra/config"); } catch { return { actif: false }; }
}

export function startEntraLogin({ tenant_id, client_id }) {
  const state = alea(), nonce = alea();
  sessionStorage.setItem(KEY, JSON.stringify({ state, nonce }));
  const p = new URLSearchParams({
    client_id,
    response_type: "id_token",
    redirect_uri: window.location.origin + "/login/entra",
    response_mode: "fragment",
    scope: "openid profile email",
    state,
    nonce,
    prompt: "select_account",
  });
  window.location.assign(`https://login.microsoftonline.com/${encodeURIComponent(tenant_id)}/oauth2/v2.0/authorize?${p}`);
}

// Lit le retour de Microsoft et l'échange contre un jeton AIPM.
export async function finishEntraLogin() {
  const h = new URLSearchParams(window.location.hash.slice(1));
  history.replaceState(null, "", window.location.pathname); // l'id_token ne reste pas dans l'URL
  let saved = null;
  try { saved = JSON.parse(sessionStorage.getItem(KEY) || "null"); } catch { /* rien */ }
  sessionStorage.removeItem(KEY);
  if (h.get("error")) throw new Error(h.get("error_description")?.split("\n")[0] || "Connexion Microsoft annulée.");
  if (!saved || !h.get("id_token") || h.get("state") !== saved.state) throw new Error("Retour de Microsoft invalide : recommencez.");
  return apiFetch("/auth/entra", { method: "POST", body: { id_token: h.get("id_token"), nonce: saved.nonce } });
}
