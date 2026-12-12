"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useApp } from "@/lib/store";
import { API_BASE } from "@/lib/config";
import { apiFetch } from "@/lib/session";
import { getAnnouncement } from "@/lib/admin";
import { entraConfig, startEntraLogin } from "@/lib/entra";
import { ROLES, isAdmin, isTutor } from "@/lib/roles";
import ThemeToggle from "@/components/ThemeToggle";
import Logo from "@/components/Logo";

// Page d'accueil selon le rôle après connexion
const landing = (u) => (isAdmin(u) ? "/admin" : isTutor(u) ? "/tuteur" : "/");

// Profils du mode démo (aucun backend, aucun mot de passe) : mêmes comptes que lib/admin.js
const DEMO = {
  membre: { id: 5, name: "Membre Un", email: "membre1@demo.aipm" },
  chef_de_projet: { id: 4, name: "Chef Démo", email: "chef@demo.aipm" },
  tuteur: { id: 2, name: "Prof. Martin", email: "tuteur@demo.aipm" },
  admin: { id: 1, name: "Admin Démo", email: "admin@demo.aipm" },
};

export default function Login() {
  const { login, user, ready } = useApp();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [pwd, setPwd] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [annonce, setAnnonce] = useState(null);
  const [entra, setEntra] = useState({ actif: false });

  useEffect(() => { if (ready && user) router.replace(landing(user)); }, [ready, user, router]);
  useEffect(() => { getAnnouncement().then(setAnnonce); entraConfig().then(setEntra); }, []);

  const submit = async (e) => {
    e.preventDefault();
    setErr("");
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) return setErr("Saisissez une adresse e-mail valide.");
    if (!pwd) return setErr("Saisissez votre mot de passe.");
    setBusy(true);
    try {
      const r = await apiFetch("/auth/login", { method: "POST", body: { email: email.trim(), mot_de_passe: pwd } });
      const u = r.utilisateur;
      setPwd(""); // le mot de passe ne reste pas en mémoire
      login({ id: u.id, name: u.nom, email: u.email, role: u.role }, r.access_token);
    } catch (x) {
      setErr(x.status === 401 ? "E-mail ou mot de passe incorrect." : x.status === 429 ? x.message + "." : "Connexion impossible pour le moment : " + x.message);
    }
    setBusy(false);
  };

  const demo = (role) => login({ ...DEMO[role], role });

  return (
    <div className="login">
      <ThemeToggle variant="corner" />
      <div className="card">
        <div className="card-brand"><Logo size={52} /><b>AIPM</b><span>Assistant de gestion de projet · ECE</span></div>
        {annonce?.maintenance && <p className="banner warn">AIPM est en maintenance : seuls les admins peuvent poser des questions.</p>}
        {annonce?.message_accueil && <p className="banner">{annonce.message_accueil}</p>}

        {API_BASE ? (
          <form onSubmit={submit} noValidate className="login-form">
            {entra.actif && (
              <>
                <button type="button" className="btn block" onClick={() => startEntraLogin(entra)}>Continuer avec le compte ECE (Microsoft)</button>
                <div className="or">ou avec un e-mail et un mot de passe</div>
              </>
            )}
            <input className="fld" type="email" placeholder="Adresse e-mail" autoComplete="username" aria-label="Adresse e-mail" value={email} onChange={(e) => setEmail(e.target.value)} />
            <input className="fld" type="password" placeholder="Mot de passe" autoComplete="current-password" aria-label="Mot de passe" value={pwd} onChange={(e) => setPwd(e.target.value)} />
            <div className="err" role="alert">{err}</div>
            <button className={"btn block " + (entra.actif ? "o" : "")} type="submit" disabled={busy}>{busy ? "Connexion…" : "Se connecter"}</button>
            <p className="note">Mot de passe oublié ? Demandez à l'admin pédagogique de le réinitialiser.</p>
          </form>
        ) : (
          <div className="demo-roles">
            <p className="note">Mode démo, sans serveur : choisissez un profil pour découvrir son espace.</p>
            {ROLES.map((r) => (
              <button key={r.key} className="role-pick" onClick={() => demo(r.key)}>
                <b>{r.label}</b><small>{r.desc}</small>
              </button>
            ))}
          </div>
        )}

        <div className="ece-foot"><span className="ece-logo"><img src="/assets/logo-ece.svg" alt="ECE Engineering School" /></span><span>Un projet de l'ECE</span></div>
        <p className="note">Pas encore de compte ? L'admin pédagogique crée les accès. Vos questions restent anonymes.</p>
      </div>
    </div>
  );
}
