"use client";
import { useRequireRole } from "@/lib/guard";
import Shell from "@/components/Shell";
import Plateforme from "@/components/admin/Platform";

export default function PlateformePage() {
  const ok = useRequireRole(["admin"]);
  if (!ok) return null;
  return (
    <Shell route="admin-plat" title="Plateforme">
      <div className="scroll">
        <div className="col wide">
          <header className="page-head">
            <h1 className="page-title">Plateforme</h1>
            <p className="tag">Prudence de l'assistant, message d'accueil et maintenance.</p>
          </header>
          <Plateforme />
        </div>
      </div>
    </Shell>
  );
}
