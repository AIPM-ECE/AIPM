"use client";
// État global (contexte React). Persistance dans localStorage pour le prototype.
// Aucun mot de passe ni donnée sensible n'est stocké.
import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { API_BASE } from "./config";
import { getToken, setToken, tokenExpired } from "./session";

const KEY = "aipm.session.v2";
const Ctx = createContext(null);
export const useApp = () => useContext(Ctx);

const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);

function load() {
  try {
    const d = JSON.parse(localStorage.getItem(KEY) || "{}");
    // Avec l'API, une session sans jeton valide n'est plus une session
    const t = getToken();
    const valid = !API_BASE || (t && !tokenExpired(t));
    if (!valid) setToken(null);
    return { user: valid ? d.user || null : null, convs: d.convs || [], feedback: d.feedback || [] };
  } catch {
    return { user: null, convs: [], feedback: [] };
  }
}

export function AppProvider({ children }) {
  const [data, setData] = useState({ user: null, convs: [], feedback: [] });
  const [ready, setReady] = useState(false); // le localStorage n'existe pas côté serveur : lecture au montage
  useEffect(() => { setData(load()); setReady(true); }, []);
  const [menuOpen, setMenuOpen] = useState(false);
  const [usage, setUsage] = useState(null);
  const [pendingId, setPendingId] = useState(null); // conversation en attente de réponse
  const [toastMsg, setToastMsg] = useState("");
  const timer = useRef();

  useEffect(() => {
    if (!ready) return;
    try { localStorage.setItem(KEY, JSON.stringify(data)); } catch { /* stockage indisponible */ }
  }, [data, ready]);

  const toast = useCallback((msg) => {
    setToastMsg(msg);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setToastMsg(""), 2600);
  }, []);

  // user : { id?, name, email?, role }   role = membre | chef_de_projet | tuteur | admin
  // token : jeton JWT renvoyé par POST /auth/login (absent en mode démo)
  const login = (user, token = null) => { setToken(token); setData((d) => ({ ...d, user })); };
  const logout = useCallback(() => { setToken(null); setMenuOpen(false); setData((d) => ({ ...d, user: null })); }, []);

  // Jeton expiré ou compte désactivé (401 de l'API) : retour à la connexion
  useEffect(() => {
    const onExpire = () => { logout(); toast("Votre session a expiré : reconnectez-vous."); };
    window.addEventListener("aipm:expire", onExpire);
    return () => window.removeEventListener("aipm:expire", onExpire);
  }, [logout, toast]);

  const createConv = (usageKey, firstQuestion) => {
    const title = firstQuestion.length > 38 ? firstQuestion.slice(0, 38) + "…" : firstQuestion;
    const c = { id: uid(), title, usage: usageKey || "autre", ts: Date.now(), messages: [] };
    setData((d) => ({ ...d, convs: [c, ...d.convs] }));
    return c.id;
  };
  const deleteConv = (id) => setData((d) => ({ ...d, convs: d.convs.filter((c) => c.id !== id) }));
  const renameConv = (id, title) => {
    const t = String(title).trim().slice(0, 60);
    if (t) setData((d) => ({ ...d, convs: d.convs.map((c) => (c.id === id ? { ...c, title: t } : c)) }));
  };
  const addMessage = (id, msg) =>
    setData((d) => ({
      ...d,
      convs: d.convs.map((c) => (c.id === id ? { ...c, ts: Date.now(), messages: [...c.messages, { ts: Date.now(), ...msg }] } : c)),
    }));
  // fbComment : le commentaire anonyme d'un 👎 (gardé pour l'espace tuteur en mode démo)
  const setMessageFb = (id, i, fb, fbComment = "") =>
    setData((d) => ({
      ...d,
      convs: d.convs.map((c) =>
        c.id === id ? { ...c, messages: c.messages.map((m, k) => (k === i ? { ...m, fb, fbComment } : m)) } : c
      ),
    }));
  const replaceMessage = (id, i, msg) =>
    setData((d) => ({
      ...d,
      convs: d.convs.map((c) =>
        c.id === id ? { ...c, messages: c.messages.map((m, k) => (k === i ? { ts: Date.now(), ...msg } : m)) } : c
      ),
    }));
  // Avis anonyme : ni nom ni e-mail.
  const addFeedback = (entry) => setData((d) => ({ ...d, feedback: [...d.feedback, { ts: Date.now(), ...entry }] }));

  const value = {
    ready, user: data.user, convs: data.convs, feedback: data.feedback,
    menuOpen, setMenuOpen, usage, setUsage, pendingId, setPendingId, toast, toastMsg,
    login, logout, createConv, deleteConv, renameConv, addMessage, replaceMessage, setMessageFb, addFeedback,
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
