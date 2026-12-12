"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useApp } from "@/lib/store";
import ThemeToggle from "@/components/ThemeToggle";
import Logo from "@/components/Logo";

export default function Login() {
  const { login, toast, user } = useApp();
  const router = useRouter();
  useEffect(() => { if (user) router.replace("/"); }, [user, router]);
  const [email, setEmail] = useState("");
  const [pwd, setPwd] = useState("");
  const [err, setErr] = useState("");

  const submit = (e) => {
    e.preventDefault();
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) return setErr("Saisissez une adresse e-mail valide.");
    if (!pwd) return setErr("Saisissez votre mot de passe.");
    const n = email.trim().split("@")[0].replace(/[._-]+/g, " ");
    login(n.charAt(0).toUpperCase() + n.slice(1), "externe"); // le mot de passe n'est ni stocké ni envoyé
  };

  return (
    <div className="login">
      <ThemeToggle variant="corner" />
      <div className="card">
      <div className="card-brand"><Logo size={52} /><b>AIPM</b><span>Assistant de gestion de projet · ECE</span></div>
      <p className="note" style={{ fontSize: 14 }}>Connectez-vous pour utiliser l'assistant. L'accès est réservé aux personnes autorisées.</p>
      <button className="btn block" onClick={() => login("Manager", "ece")}>Continuer avec le compte ECE (Microsoft)</button>
      <div className="or">ou, utilisateur externe</div>
      <form onSubmit={submit} noValidate>
        <input className="fld" type="email" placeholder="Adresse e-mail" autoComplete="username" aria-label="Adresse e-mail" value={email} onChange={(e) => setEmail(e.target.value)} />
        <input className="fld" type="password" placeholder="Mot de passe" autoComplete="current-password" aria-label="Mot de passe" style={{ marginTop: 10 }} value={pwd} onChange={(e) => setPwd(e.target.value)} />
        <div className="err" role="alert">{err}</div>
        <button className="btn o block" type="submit">Se connecter</button>
      </form>
      <a href="#/login" onClick={(e) => { e.preventDefault(); toast("Réinitialisation du mot de passe : à brancher."); }}>Mot de passe oublié ?</a>
      <p className="note">Pas encore de compte ? Demandez un accès à l'équipe du projet. Vos avis restent anonymes.</p>
      <div className="ece-foot"><span className="ece-logo"><img src="/assets/logo-ece.svg" alt="ECE Engineering School" /></span><span>Un projet de l'ECE</span></div>
      <p className="note proto">Prototype : la vérification réelle (Microsoft Entra ID, comptes externes) reste à brancher.</p>
    </div></div>
  );
}
