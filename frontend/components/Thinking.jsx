"use client";
// Réflexion de l'assistant, comme dans la maquette : les étapes s'allument une à une
// (recherche dans les sources, vérification du seuil, rédaction) au lieu d'un simple texte.
import { useEffect, useState } from "react";
import Logo from "@/components/Logo";
import { IconCheck } from "@/components/Icons";
import { listSources } from "@/lib/suivi";

let nbSources = null; // gardé pour la session : la liste des sources change rarement

export default function Thinking() {
  const [t, setT] = useState(0);
  const [n, setN] = useState(nbSources);
  useEffect(() => {
    const start = performance.now();
    const id = setInterval(() => setT((performance.now() - start) / 1000), 100);
    if (nbSources == null) listSources().then((d) => { nbSources = d.sources.length; setN(nbSources); }).catch(() => {});
    return () => clearInterval(id);
  }, []);
  const etapes = [
    { t: `Recherche dans ${n ? `les ${n} sources validées` : "les sources validées"}`, s: "Passages les plus proches de votre question", fin: 0.9 },
    { t: "Vérification du seuil de confiance", s: "Assez fiable pour répondre ?", fin: 1.7 },
    { t: "Rédaction de la réponse sourcée", s: "Chaque phrase reliée à sa source", fin: Infinity },
  ];
  return (
    <div className="think" role="status" aria-live="polite">
      <span className="orb" aria-hidden="true"><Logo size={20} /></span>
      <ol className="steps">
        {etapes.map((e, i) => {
          const debut = i ? etapes[i - 1].fin : 0;
          const etat = t >= e.fin ? "done" : t >= debut ? "on" : "todo";
          return (
            <li key={i} className={etat}>
              <span className="bul">{etat === "done" ? <IconCheck size={13} /> : null}</span>
              <span><b>{e.t}{etat === "on" ? "…" : ""}</b><small>{etat === "done" ? "Fait" : e.s}</small></span>
            </li>
          );
        })}
      </ol>
      <span className="elapsed">{t.toFixed(1).replace(".", ",")} s</span>
    </div>
  );
}
