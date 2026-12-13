"use client";
import { useRequireRole } from "@/lib/guard";
import { useApp } from "@/lib/store";
import { useLive } from "@/lib/live";
import { getDashboard } from "@/lib/suivi";
import { listUsers } from "@/lib/admin";
import Shell from "@/components/Shell";
import Dashboard from "@/components/Dashboard";

// Dashboard de l'admin pédagogique : chiffres réels de la plateforme, relus toutes les 10 s.
export default function AdminDashboard() {
  const ok = useRequireRole(["admin"]);
  const { convs, user } = useApp();
  const live = useLive(async () => getDashboard({ convs, user, users: await listUsers() }), [convs.length]);
  if (!ok) return null;
  return (
    <Shell route="admin" title="Dashboard">
      <div className="scroll">
        <Dashboard live={live} admin title="Dashboard" intro="Toute l'activité de la plateforme, en temps réel." />
      </div>
    </Shell>
  );
}
