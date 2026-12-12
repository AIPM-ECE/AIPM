"use client";
// Protection des pages : renvoie vers /login tant que l'utilisateur n'est pas connecté.
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useApp } from "./store";

// Page réservée à certains rôles : les autres sont renvoyés vers l'accueil.
export function useRequireRole(roles) {
  const ok = useRequireUser();
  const { user, toast } = useApp();
  const router = useRouter();
  const allowed = ok && roles.includes(user.role);
  useEffect(() => {
    if (ok && !allowed) { toast("Cet espace est réservé."); router.replace("/"); }
  }, [ok, allowed, router, toast]);
  return allowed;
}

export function useRequireUser() {
  const { user, ready } = useApp();
  const router = useRouter();
  useEffect(() => { if (ready && !user) router.replace("/login"); }, [ready, user, router]);
  return ready && !!user;
}
