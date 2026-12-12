"use client";
import { useEffect, useState } from "react";
import { useRequireRole } from "@/lib/guard";
import { useApp } from "@/lib/store";
import { roleLabel } from "@/lib/roles";
import { tutorQuestions } from "@/lib/admin";
import Shell from "@/components/Shell";

const TABS = [
  { key: "refus", label: "Refus à traiter", query: { refus: true }, empty: "Aucun refus : AIPM a trouvé une source pour chaque question." },
  { key: "avis", label: "Avis négatifs", query: { avis_negatif: true }, empty: "Aucune réponse mal notée pour l'instant." },
  { key: "toutes", label: "Toutes les questions", query: {}, empty: "Aucune question posée pour l'instant." },
];

const fmt = (d) => (d ? new Date(d).toLocaleString("fr-FR", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "");

export default function TuteurPage() {
  const ok = useRequireRole(["tuteur", "admin"]);
  const { toast, user } = useApp();
  const [tab, setTab] = useState("refus");
  const [list, setList] = useState(null);
  const cur = TABS.find((t) => t.key === tab);

  useEffect(() => {
    if (!ok) return;
    setList(null);
    tutorQuestions(cur.query).then(setList).catch((e) => { toast(e.message); setList([]); });
  }, [ok, tab]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!ok) return null;
  return (
    <Shell route="tuteur" title="Espace tuteur">
      <div className="scroll">
        <div className="col wide">
          <header className="page-head">
            <h1 className="page-title">Espace tuteur</h1>
            <p className="tag">Bonjour {user.name}. Voici ce que les équipes demandent à AIPM, de façon anonyme : le rôle, jamais la personne.</p>
          </header>
          <nav className="tabs" role="tablist" aria-label="Filtrer les questions">
            {TABS.map((t) => (
              <button key={t.key} role="tab" aria-selected={tab === t.key} className={tab === t.key ? "on" : ""} onClick={() => setTab(t.key)}>{t.label}</button>
            ))}
          </nav>
          {!list ? <p className="tag">Chargement…</p> : list.length === 0 ? <p className="empty">{cur.empty}</p> : (
            <ul className="qlist">
              {list.map((q) => (
                <li key={q.id} className="qcard">
                  <div className="qmeta">
                    <span>{q.projet}</span><span>{roleLabel(q.role)}</span><span>{fmt(q.cree_le)}</span>
                    {q.refus ? <span className="badge warn">Refusée</span> : <span className="badge ece">Confiance {Math.round(q.confiance * 100)} %</span>}
                    {q.pouces_bas > 0 && <span className="badge bad">{q.pouces_bas} avis négatif{q.pouces_bas > 1 ? "s" : ""}</span>}
                  </div>
                  <p className="qtext">{q.question}</p>
                  {q.commentaires?.length > 0 && (
                    <ul className="comments">{q.commentaires.map((c, i) => <li key={i}>« {c} »</li>)}</ul>
                  )}
                  {q.refus && <p className="tag">AIPM n'a pas trouvé de source assez fiable. Une réponse en séance ou une source à ajouter ?</p>}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </Shell>
  );
}
