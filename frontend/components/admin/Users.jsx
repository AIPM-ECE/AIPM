"use client";
import { useCallback, useEffect, useMemo, useState } from "react";
import { useApp } from "@/lib/store";
import { API_BASE } from "@/lib/config";
import { ROLES, roleLabel } from "@/lib/roles";
import { createUser, listUsers, updateUser } from "@/lib/admin";
import { IconPlus, IconSearch, IconClose } from "@/components/Icons";

const fmtDate = (d) => (d ? new Date(d).toLocaleDateString("fr-FR", { day: "numeric", month: "short" }) : "Jamais");

// Mot de passe provisoire lisible, tiré au hasard dans le navigateur
function provisoire() {
  const c = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789";
  const a = crypto.getRandomValues(new Uint32Array(14));
  return Array.from(a, (x) => c[x % c.length]).join("").replace(/(.{4})(?=.)/g, "$1-");
}

function NouveauCompte({ onClose, onCreated }) {
  const { toast } = useApp();
  const [f, setF] = useState({ nom: "", email: "", role: "membre", mot_de_passe: provisoire() });
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const submit = async (e) => {
    e.preventDefault();
    if (!f.nom.trim()) return setErr("Indiquez le nom.");
    if (!/^\S+@\S+\.\S+$/.test(f.email.trim())) return setErr("Adresse e-mail invalide.");
    if (f.mot_de_passe.length < 10) return setErr("Le mot de passe provisoire doit faire au moins 10 caractères.");
    setBusy(true);
    try {
      const u = await createUser({ ...f, nom: f.nom.trim(), email: f.email.trim() });
      toast("Compte créé. Transmettez le mot de passe provisoire à la personne.");
      onCreated(u);
    } catch (x) { setErr(x.message); setBusy(false); }
  };
  return (
    <div className="overlay" role="dialog" aria-modal="true" aria-label="Ajouter un compte">
      <form className="modal" onSubmit={submit} noValidate>
        <div className="modal-head"><h2>Ajouter un compte</h2><button type="button" className="ib" aria-label="Fermer" onClick={onClose}><IconClose /></button></div>
        <label className="lbl">Nom<input className="fld" value={f.nom} onChange={set("nom")} autoFocus maxLength={120} /></label>
        <label className="lbl">E-mail<input className="fld" type="email" value={f.email} onChange={set("email")} placeholder="prenom.nom@edu.ece.fr" /></label>
        <label className="lbl">Rôle
          <select className="fld" value={f.role} onChange={set("role")}>{ROLES.map((r) => <option key={r.key} value={r.key}>{r.label}</option>)}</select>
        </label>
        <p className="tag">{ROLES.find((r) => r.key === f.role).desc}</p>
        <label className="lbl">Mot de passe provisoire
          <div className="pw"><input className="fld mono" value={f.mot_de_passe} onChange={set("mot_de_passe")} autoComplete="new-password" />
            <button type="button" className="btn o" onClick={() => setF({ ...f, mot_de_passe: provisoire() })}>Générer</button></div>
        </label>
        <p className="tag">{API_BASE ? "La personne pourra le changer après sa première connexion." : "Mode démo : le mot de passe n'est pas enregistré."}</p>
        <div className="err" role="alert">{err}</div>
        <div className="row end"><button type="button" className="btn o" onClick={onClose}>Annuler</button><button className="btn" disabled={busy}>{busy ? "Création…" : "Créer le compte"}</button></div>
      </form>
    </div>
  );
}

function ReinitMotDePasse({ u, onClose }) {
  const { toast, user } = useApp();
  const [pw, setPw] = useState(provisoire());
  const [err, setErr] = useState("");
  const submit = async (e) => {
    e.preventDefault();
    if (pw.length < 10) return setErr("10 caractères minimum.");
    try { await updateUser(u.id, { mot_de_passe: pw }, user.id); toast("Mot de passe réinitialisé pour " + u.nom + "."); onClose(); }
    catch (x) { setErr(x.message); }
  };
  return (
    <div className="overlay" role="dialog" aria-modal="true" aria-label="Réinitialiser le mot de passe">
      <form className="modal" onSubmit={submit} noValidate>
        <div className="modal-head"><h2>Nouveau mot de passe</h2><button type="button" className="ib" aria-label="Fermer" onClick={onClose}><IconClose /></button></div>
        <p className="tag">Pour <b>{u.nom}</b> ({u.email}). Transmettez-le par un canal sûr.</p>
        <div className="pw"><input className="fld mono" value={pw} onChange={(e) => setPw(e.target.value)} autoComplete="new-password" aria-label="Nouveau mot de passe" />
          <button type="button" className="btn o" onClick={() => setPw(provisoire())}>Générer</button></div>
        <div className="err" role="alert">{err}</div>
        <div className="row end"><button type="button" className="btn o" onClick={onClose}>Annuler</button><button className="btn">Réinitialiser</button></div>
      </form>
    </div>
  );
}

export default function Comptes() {
  const { toast, user } = useApp();
  const [list, setList] = useState(null);
  const [q, setQ] = useState("");
  const [role, setRole] = useState("");
  const [adding, setAdding] = useState(false);
  const [reset, setReset] = useState(null);
  const load = useCallback(() => listUsers().then(setList).catch((e) => toast(e.message)), [toast]);
  useEffect(() => { load(); }, [load]);

  const shown = useMemo(() => (list || []).filter((u) =>
    (!role || u.role === role) && (u.nom + " " + u.email).toLowerCase().includes(q.trim().toLowerCase())), [list, q, role]);

  const change = async (u, changes, msg) => {
    try {
      const n = await updateUser(u.id, changes, user.id);
      setList((l) => l.map((x) => (x.id === u.id ? { ...x, ...n } : x)));
      toast(msg);
    } catch (x) { toast(x.message); }
  };

  const parRole = ROLES.map((r) => ({ ...r, n: (list || []).filter((u) => u.role === r.key).length }));
  return (
    <>
      <div className="chips" role="group" aria-label="Filtrer par rôle">
        <button className={"chip " + (!role ? "on" : "")} onClick={() => setRole("")}>Tous <b>{list?.length ?? "…"}</b></button>
        {parRole.map((r) => (
          <button key={r.key} className={"chip " + (role === r.key ? "on" : "")} onClick={() => setRole(role === r.key ? "" : r.key)}>{r.label} <b>{r.n}</b></button>
        ))}
      </div>
      <div className="toolbar">
        <div className="searchbox grow"><span className="si"><IconSearch /></span>
          <input type="text" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Rechercher un nom ou un e-mail…" aria-label="Rechercher un compte" /></div>
        <select className="fld slim" value={role} onChange={(e) => setRole(e.target.value)} aria-label="Filtrer par rôle">
          <option value="">Tous les rôles</option>{ROLES.map((r) => <option key={r.key} value={r.key}>{r.label}</option>)}
        </select>
        <button className="btn" onClick={() => setAdding(true)}><IconPlus size={16} /> Ajouter un compte</button>
      </div>
      {!list ? <p className="tag">Chargement…</p> : (
        <div className="tablewrap">
          <table className="users">
            <thead><tr><th>Personne</th><th>Rôle</th><th>Statut</th><th>Dernière connexion</th><th><span className="sr">Actions</span></th></tr></thead>
            <tbody>
              {shown.map((u) => (
                <tr key={u.id} className={u.actif ? "" : "off"}>
                  <td><div className="person"><span className="av sm">{u.nom.charAt(0).toUpperCase()}</span><div><b>{u.nom}{u.id === user.id && <em> (vous)</em>}</b><small>{u.email}</small></div></div></td>
                  <td>
                    <select className="fld slim" value={u.role} aria-label={"Rôle de " + u.nom}
                      onChange={(e) => change(u, { role: e.target.value }, u.nom + " est maintenant " + roleLabel(e.target.value).toLowerCase() + ".")}>
                      {ROLES.map((r) => <option key={r.key} value={r.key}>{r.label}</option>)}
                    </select>
                  </td>
                  <td>
                    <button className={"pill " + (u.actif ? "on" : "")} role="switch" aria-checked={u.actif} aria-label={"Compte actif : " + u.nom}
                      onClick={() => change(u, { actif: !u.actif }, u.actif ? "Compte désactivé." : "Compte réactivé.")}>
                      {u.actif ? "Actif" : "Désactivé"}
                    </button>
                  </td>
                  <td className="muted">{fmtDate(u.derniere_connexion)}</td>
                  <td><button className="link" onClick={() => setReset(u)}>Mot de passe</button></td>
                </tr>
              ))}
              {shown.length === 0 && <tr><td colSpan={5} className="muted">Aucun compte ne correspond.</td></tr>}
            </tbody>
          </table>
        </div>
      )}
      {adding && <NouveauCompte onClose={() => setAdding(false)} onCreated={(u) => { setList((l) => [...l, u]); setAdding(false); }} />}
      {reset && <ReinitMotDePasse u={reset} onClose={() => setReset(null)} />}
    </>
  );
}
