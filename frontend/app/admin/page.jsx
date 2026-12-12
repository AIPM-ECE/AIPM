"use client";
import { useCallback, useEffect, useMemo, useState } from "react";
import { useRequireRole } from "@/lib/guard";
import { useApp } from "@/lib/store";
import { API_BASE } from "@/lib/config";
import { ROLES, roleLabel } from "@/lib/roles";
import { createUser, getPlatform, getStats, listSources, listUsers, savePlatform, updateUser } from "@/lib/admin";
import Shell from "@/components/Shell";
import { IconPlus, IconSearch, IconClose } from "@/components/Icons";

const TABS = [
  { key: "apercu", label: "Vue d'ensemble" },
  { key: "comptes", label: "Utilisateurs" },
  { key: "plateforme", label: "Plateforme" },
  { key: "sources", label: "Sources" },
];

const fmtDate = (d) => (d ? new Date(d).toLocaleDateString("fr-FR", { day: "numeric", month: "short" }) : "Jamais");
const pct = (a, b) => (b ? Math.round((a / b) * 100) : 0);

// Mot de passe provisoire lisible, tiré au hasard dans le navigateur
function provisoire() {
  const c = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789";
  const a = crypto.getRandomValues(new Uint32Array(14));
  return Array.from(a, (x) => c[x % c.length]).join("").replace(/(.{4})(?=.)/g, "$1-");
}

/* ---------- Vue d'ensemble ---------- */
function Apercu() {
  const { convs } = useApp();
  const [s, setS] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { getStats(convs).then(setS).catch((e) => setErr(e.message)); }, [convs]);
  if (err) return <p className="err">{err}</p>;
  if (!s) return <p className="tag">Chargement…</p>;
  const total = Object.values(s.utilisateurs).reduce((a, b) => a + b, 0);
  const avis = s.retours_positifs + s.retours_negatifs;
  return (
    <>
      <div className="kpis">
        <div className="kpi"><small>Comptes actifs</small><b>{s.utilisateurs_actifs}</b><span>sur {total} comptes</span></div>
        <div className="kpi"><small>Questions posées</small><b>{s.questions}</b><span>{s.projets} espaces projet</span></div>
        <div className="kpi"><small>Taux de refus</small><b>{pct(s.refus, s.questions)} %</b><span>{s.refus} refus, renvoyés au tuteur</span></div>
        <div className="kpi"><small>Avis utiles</small><b>{pct(s.retours_positifs, avis)} %</b><span>{s.retours_negatifs} avis négatifs à revoir</span></div>
      </div>
      <section className="panel">
        <h3>Comptes par rôle</h3>
        {ROLES.map((r) => (
          <div key={r.key} className="bar-row">
            <span>{r.label}</span>
            <div className="bar"><i style={{ width: pct(s.utilisateurs[r.key], total) + "%" }} /></div>
            <b>{s.utilisateurs[r.key]}</b>
          </div>
        ))}
      </section>
    </>
  );
}

/* ---------- Utilisateurs ---------- */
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

function Comptes() {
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

  return (
    <>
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

/* ---------- Plateforme ---------- */
function Plateforme() {
  const { toast } = useApp();
  const [p, setP] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { getPlatform().then(setP).catch((e) => toast(e.message)); }, [toast]);
  if (!p) return <p className="tag">Chargement…</p>;
  const seuil = p.seuil_confiance ?? 0.79;
  const save = async () => {
    setBusy(true);
    try { setP(await savePlatform(p)); toast("Réglages enregistrés."); } catch (x) { toast(x.message); }
    setBusy(false);
  };
  return (
    <div className="settings">
      <section className="panel">
        <h3>Seuil de confiance</h3>
        <p className="tag">Sous ce score de similarité, AIPM refuse de répondre et renvoie vers le tuteur. Plus haut = plus prudent, plus de refus.</p>
        <div className="range">
          <input type="range" min="0.5" max="0.95" step="0.01" value={seuil} aria-label="Seuil de confiance"
            onChange={(e) => setP({ ...p, seuil_confiance: +e.target.value })} />
          <b>{seuil.toFixed(2)}</b>
        </div>
        <div className="row"><button className="link" onClick={() => setP({ ...p, seuil_confiance: null })}>Revenir à la valeur par défaut (0,79)</button></div>
      </section>
      <section className="panel">
        <h3>Message d'accueil</h3>
        <p className="tag">Affiché sur la page de connexion (rendu d'un jalon, consigne, information).</p>
        <textarea className="fld" rows={3} maxLength={500} value={p.message_accueil} placeholder="Ex. : Revue sponsor le 18/12, pensez à déposer le Project Plan."
          onChange={(e) => setP({ ...p, message_accueil: e.target.value.replace(/[<>]/g, "") })} />
      </section>
      <section className="panel row-between">
        <div><h3>Mode maintenance</h3><p className="tag">Les questions sont suspendues pour tous, sauf les admins.</p></div>
        <button className={"switch " + (p.maintenance ? "on" : "")} role="switch" aria-checked={p.maintenance} aria-label="Mode maintenance"
          onClick={() => setP({ ...p, maintenance: !p.maintenance })}><span className="knob" /></button>
      </section>
      <div className="row end"><button className="btn" onClick={save} disabled={busy}>{busy ? "Enregistrement…" : "Enregistrer"}</button></div>
    </div>
  );
}

/* ---------- Sources ---------- */
function Sources() {
  const { toast } = useApp();
  const [list, setList] = useState(null);
  useEffect(() => { listSources().then(setList).catch((e) => toast(e.message)); }, [toast]);
  if (!list) return <p className="tag">Chargement…</p>;
  return (
    <>
      <p className="tag">Documents validés et indexés. L'ajout de sources se fait par l'ingestion (catalogue.toml).</p>
      <div className="tablewrap">
        <table>
          <thead><tr><th>Document</th><th>Étiquette</th><th>Catégorie</th><th>Version</th><th>Passages</th><th>Ajouté</th></tr></thead>
          <tbody>
            {list.map((s) => (
              <tr key={s.id}>
                <td><b>{s.titre}</b> <small className="muted">· {s.type.toUpperCase()}</small></td>
                <td><span className={"badge " + (s.etiquette === "Règle ECE" ? "ece" : "prat")}>{s.etiquette}</span></td>
                <td>{s.categorie}</td><td>{s.version}</td><td>{s.passages}</td><td className="muted">{fmtDate(s.ajoutee_le)}</td>
              </tr>
            ))}
            {list.length === 0 && <tr><td colSpan={6} className="muted">Aucune source indexée.</td></tr>}
          </tbody>
        </table>
      </div>
    </>
  );
}

export default function AdminPage() {
  const ok = useRequireRole(["admin"]);
  const [tab, setTab] = useState("apercu");
  if (!ok) return null;
  return (
    <Shell route="admin" title="Back office">
      <div className="scroll">
        <div className="col wide">
          <header className="page-head">
            <h1 className="page-title">Back office</h1>
            <p className="tag">Admin pédagogique : comptes, réglages et sources de la plateforme.</p>
          </header>
          <nav className="tabs" role="tablist" aria-label="Sections du back office">
            {TABS.map((t) => (
              <button key={t.key} role="tab" aria-selected={tab === t.key} className={tab === t.key ? "on" : ""} onClick={() => setTab(t.key)}>{t.label}</button>
            ))}
          </nav>
          {tab === "apercu" && <Apercu />}
          {tab === "comptes" && <Comptes />}
          {tab === "plateforme" && <Plateforme />}
          {tab === "sources" && <Sources />}
        </div>
      </div>
    </Shell>
  );
}
