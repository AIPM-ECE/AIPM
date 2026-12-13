"use client";
import { useRequireRole } from "@/lib/guard";
import Shell from "@/components/Shell";
import Comptes from "@/components/admin/Users";

export default function UtilisateursPage() {
  const ok = useRequireRole(["admin"]);
  if (!ok) return null;
  return (
    <Shell route="admin-users" title="Utilisateurs">
      <div className="scroll">
        <div className="col wide">
          <header className="page-head">
            <h1 className="page-title">Utilisateurs</h1>
            <p className="tag">Créez les accès, changez les rôles, désactivez un compte ou réinitialisez un mot de passe.</p>
          </header>
          <Comptes />
        </div>
      </div>
    </Shell>
  );
}
