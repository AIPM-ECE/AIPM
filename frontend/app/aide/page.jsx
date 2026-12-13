"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useRequireUser } from "@/lib/guard";
import { useApp } from "@/lib/store";
import { tutorAnswers } from "@/lib/suivi";
import { isAdmin, isTutor } from "@/lib/roles";
import Shell from "@/components/Shell";

const GUIDE = [
  { t: "Poser une question", d: "Choisissez un besoin (planifier, réunion, risques, rapport) ou écrivez librement. Une question précise donne une réponse précise : citez le livrable, le jalon ou le modèle concerné." },
  { t: "Lire une réponse", d: "Chaque phrase importante porte une pastille numérotée : elle renvoie au passage exact de la source, affiché à droite (ou en bas sur téléphone). L'étiquette dit s'il s'agit d'une règle ECE ou d'une bonne pratique générale." },
  { t: "Le score de confiance", d: "Il mesure à quel point les passages trouvés correspondent à votre question. Sous le seuil fixé par l'admin pédagogique, l'assistant préfère ne pas répondre." },
  { t: "Quand l'assistant refuse", d: "Il n'invente jamais : hors du cadre du cours, ou sans source fiable, il le dit. La question part alors dans la file de votre tuteur, qui peut publier une réponse ci-dessous." },
  { t: "Donner son avis", d: "👍 Utile ou 👎 À améliorer, avec un commentaire si vous voulez. Les avis sont anonymes et aident les tuteurs à corriger les sources." },
  { t: "Vos données", d: "Les questions sont enregistrées sans votre nom : seul votre rôle est gardé. Les pièces jointes ne sont pas conservées dans l'historique." },
];

const FAQ = [
  { q: "Pourquoi l'assistant ne répond-il pas à ma question ?", r: "Elle sort probablement du cours de gestion de projet, ou aucun document validé ne la couvre assez bien. Reformulez avec les mots du cours, ou attendez la réponse du tuteur." },
  { q: "Puis-je lui demander de faire mon livrable ?", r: "Non : il explique, guide et cite le cours, mais ne rédige pas vos rendus à votre place." },
  { q: "D'où viennent les réponses ?", r: "Uniquement des sources validées par le sponsor et l'admin pédagogique, consultables dans « Sources validées »." },
  { q: "Mon tuteur voit-il qui a posé la question ?", r: "Non. Il voit la question, le rôle (membre, chef de projet…) et l'espace projet, jamais le nom." },
  { q: "J'ai oublié mon mot de passe.", r: "Demandez à l'admin pédagogique de le réinitialiser, ou utilisez la connexion avec votre compte ECE si elle est activée." },
];

export default function AidePage() {
  const ok = useRequireUser();
  const { convs, user } = useApp();
  const router = useRouter();
  const [rep, setRep] = useState(null);
  const [open, setOpen] = useState(0);
  useEffect(() => { if (ok) tutorAnswers(convs).then(setRep).catch(() => setRep([])); }, [ok, convs]);
  if (!ok) return null;
  return (
    <Shell route="aide" title="Aide">
      <div className="scroll">
        <div className="col wide">
          <div className="dash-head">
            <div>
              <h1>Aide</h1>
              <p className="note">Comment tirer le meilleur d'AIPM, et les réponses des tuteurs aux questions difficiles.</p>
            </div>
          </div>

          <div className="guide">
            {GUIDE.map((g, i) => (
              <section key={g.t} className="gcard"><span className="gnum">{i + 1}</span><b>{g.t}</b><p>{g.d}</p></section>
            ))}
          </div>

          <section className="panel">
            <div className="ph"><h3>Réponses des tuteurs</h3><span className="note">Questions que l'assistant n'a pas su traiter · anonymes</span></div>
            {rep === null && <div className="sk" />}
            {rep?.length === 0 && <p className="note">Aucune réponse publiée pour l'instant.</p>}
            <ul className="faq-t">
              {(rep || []).map((r) => (
                <li key={r.id}><b>{r.question}</b><p>{r.reponse}</p>{r.traite_le && <small>Publiée le {new Date(r.traite_le).toLocaleDateString("fr-FR")}</small>}</li>
              ))}
            </ul>
          </section>

          <section className="panel">
            <h3>Questions fréquentes</h3>
            <div className="faq">
              {FAQ.map((f, i) => (
                <div key={f.q} className={"fq " + (open === i ? "open" : "")}>
                  <button aria-expanded={open === i} onClick={() => setOpen(open === i ? -1 : i)}>{f.q}<span aria-hidden="true">+</span></button>
                  {open === i && <p>{f.r}</p>}
                </div>
              ))}
            </div>
          </section>

          {(isTutor(user) || isAdmin(user)) && (
            <section className="panel">
              <h3>Pour les tuteurs et l'admin</h3>
              <p className="note">Les refus et les avis négatifs arrivent dans « Questions à traiter ». Une réponse publiée apparaît ici, sans nom. L'admin ajoute les documents manquants dans « Sources » (formats .pdf, .docx, .xlsx, .txt).</p>
              <div className="row"><button className="btn o" onClick={() => router.push("/tuteur/questions")}>Questions à traiter</button>{isAdmin(user) && <button className="btn o" onClick={() => router.push("/sources")}>Gérer les sources</button>}</div>
            </section>
          )}
        </div>
      </div>
    </Shell>
  );
}
