"use client";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useApp } from "@/lib/store";
import { finishEntraLogin } from "@/lib/entra";
import { isAdmin, isTutor } from "@/lib/roles";
import Logo from "@/components/Logo";

// Retour de Microsoft après « Continuer avec le compte ECE ».
export default function EntraRetour() {
  const { login } = useApp();
  const router = useRouter();
  const [err, setErr] = useState("");
  const done = useRef(false);

  useEffect(() => {
    if (done.current) return; // une seule fois, même en double rendu de développement
    done.current = true;
    finishEntraLogin()
      .then((r) => {
        const u = r.utilisateur;
        const user = { id: u.id, name: u.nom, email: u.email, role: u.role };
        login(user, r.access_token);
        router.replace(isAdmin(user) ? "/admin" : isTutor(user) ? "/tuteur" : "/");
      })
      .catch((e) => setErr(e.message));
  }, [login, router]);

  return (
    <div className="login">
      <div className="card">
        <div className="card-brand"><Logo size={52} /><b>AIPM</b></div>
        {err ? (
          <>
            <p className="err" role="alert" style={{ textAlign: "center" }}>{err}</p>
            <button className="btn block" onClick={() => router.replace("/login")}>Retour à la connexion</button>
          </>
        ) : (
          <p className="note" role="status">Connexion avec votre compte ECE…</p>
        )}
      </div>
    </div>
  );
}
