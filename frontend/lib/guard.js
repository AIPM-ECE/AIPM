"use client";
// Protection des pages : renvoie vers /login tant que l'utilisateur n'est pas connecté.
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useApp } from "./store";

export function useRequireUser() {
  const { user, ready } = useApp();
  const router = useRouter();
  useEffect(() => { if (ready && !user) router.replace("/login"); }, [ready, user, router]);
  return ready && !!user;
}
