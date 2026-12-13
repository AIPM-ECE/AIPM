"use client";
import { useRequireRole } from "@/lib/guard";
import { useApp } from "@/lib/store";
import { useLive } from "@/lib/live";
import { getDashboard } from "@/lib/suivi";
import Shell from "@/components/Shell";
import Dashboard from "@/components/Dashboard";

// Dashboard du tuteur / sponsor : questions des équipes, refus et avis à traiter, en direct.
export default function TuteurDashboard() {
  const ok = useRequireRole(["tuteur", "admin"]);
  const { convs, user } = useApp();
  const live = useLive(() => getDashboard({ convs, user }), [convs.length]);
  if (!ok) return null;
  return (
    <Shell route="tuteur" title="Espace tuteur">
      <div className="scroll">
        <Dashboard live={live} title="Espace tuteur" intro="Ce que demandent les équipes, ce que l'assistant n'a pas su traiter, en temps réel." />
      </div>
    </Shell>
  );
}
