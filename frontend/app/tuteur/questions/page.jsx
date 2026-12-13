"use client";
// File du tuteur : on clique sur une question pour voir la réponse, les sources et les avis,
// puis on agit (publier une réponse, signaler une source manquante, confirmer le refus).
import { Suspense, useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useRequireRole } from "@/lib/guard";
import { useApp } from "@/lib/store";
import { useLive } from "@/lib/live";
import { ACTIONS, questionDetail, treatQuestion, tutorQueue } from "@/lib/suivi";
import { roleLabel } from "@/lib/roles";
import Shell from "@/components/Shell";
import { Live } from "@/components/Charts";
import { IconArrowLeft, IconCheck, IconClose, IconInbox } from "@/components/Icons";

const VUES = [
  { key: "refus", label: "Refus à traiter", vide: "Aucun refus en attente. L'assistant a su répondre à tout." },
  { key: "avis", label: "Avis négatifs", vide: "Aucun avis négatif en attente." },
  { key: "traitees", label: "Traitées", vide: "Rien de traité pour l'instant." },
  { key: "toutes", label: "Toutes", vide: "Aucune question enregistrée." },
];
const quand = (iso) => (iso ? new Date(iso).toLocaleString("fr-FR", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "");

function Detail({ id, onClose, onDone }) {
  const { convs, toast } = useApp();
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [choix, setChoix] = useState(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setD(null); setErr(""); setChoix(null); setNote("");
    questionDetail(id, convs).then((x) => { setD(x); setNote(x.note_tuteur || ""); }).catch((e) => setErr(e.message));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  const act = async (action) => {
    setBusy(true);
    try {
      const x = await treatQuestion(id, action, action === "repondu" || action === "source_manquante" ? note : null, convs);
      setD(x); setChoix(null);
      toast(action ? ACTIONS[action].label + "." : "Question rouverte.");
      onDone();
    } catch (e) { toast(e.message); }
    setBusy(false);
  };

  return (
    <aside className="drawer" role="dialog" aria-modal="false" aria-label="Détail de la question">
      <div className="drawer-head">
        <button className="ib only-m" aria-label="Retour à la liste" onClick={onClose}><IconArrowLeft /></button>
        <b>Question</b>
        <button className="ib" aria-label="Fermer" onClick={onClose}><IconClose /></button>
      </div>
      {err && <p className="err">{err}</p>}
      {!d && !err && <div className="sk tall" />}
      {d && (
        <div className="drawer-body">
          <div className="qmeta">
            <span className={"badge " + (d.refus ? "warn" : "ece")}>{d.refus ? "Refus" : `Confiance ${Math.round(d.confiance * 100)} %`}</span>
            <span className="note">{roleLabel(d.role)} · {d.projet} · {quand(d.cree_le)}</span>
          </div>
          <blockquote className="bigq">{d.question}</blockquote>

          <section className="dsec">
            <h4>Ce que l'assistant a répondu</h4>
            {d.refus ? (
              <p className="note">Aucune réponse : pas de source assez fiable parmi les documents validés, ou question hors du cadre du cours.</p>
            ) : <p className="ans">{d.reponse}</p>}
            {d.citations?.length > 0 && (
              <ul className="mini-src">{d.citations.map((c) => <li key={c.numero}><span className="n">{c.numero}</span>{c.document}{c.section ? ` · ${c.section}` : ""}</li>)}</ul>
            )}
          </section>

          {d.avis?.length > 0 && (
            <section className="dsec">
              <h4>Avis des étudiants</h4>
              <ul className="avis">{d.avis.map((a, i) => <li key={i}>{a.pouce > 0 ? "👍" : "👎"} {a.commentaire || <span className="note">sans commentaire</span>}</li>)}</ul>
            </section>
          )}

          {d.traite_le ? (
            <section className={"done " + ACTIONS[d.action]?.tone}>
              <div><IconCheck size={16} /> <b>{ACTIONS[d.action]?.label}</b> <span className="note">le {quand(d.traite_le)}</span></div>
              {d.note_tuteur && <p>{d.note_tuteur}</p>}
              <button className="link" onClick={() => act(null)} disabled={busy}>Rouvrir la question</button>
            </section>
          ) : (
            <section className="dsec">
              <h4>Que faire ?</h4>
              <div className="actions3">
                {Object.entries(ACTIONS).map(([k, a]) => (
                  <button key={k} className={"actcard " + a.tone + (choix === k ? " on" : "")} onClick={() => setChoix(k)} aria-pressed={choix === k}>
                    <b>{a.verbe}</b><small>{a.desc}</small>
                  </button>
                ))}
              </div>
              {choix && (
                <div className="actform">
                  {choix !== "hors_cadre" && (
                    <label className="lbl">{choix === "repondu" ? "Votre réponse (publiée dans l'aide, sans nom)" : "Quel document manque ? (note pour l'admin)"}
                      <textarea className="fld" rows={choix === "repondu" ? 5 : 3} maxLength={4000} value={note} autoFocus onChange={(e) => setNote(e.target.value)}
                        placeholder={choix === "repondu" ? "Ex. : la note du QCM n'est pas communiquée à l'avance ; voir le règlement des examens." : "Ex. : le règlement des examens 2026."} />
                    </label>
                  )}
                  <div className="row end">
                    <button className="btn o" onClick={() => setChoix(null)}>Annuler</button>
                    <button className="btn" disabled={busy || (choix === "repondu" && !note.trim())} onClick={() => act(choix)}>
                      {busy ? "Enregistrement…" : choix === "repondu" ? "Publier la réponse" : "Valider"}
                    </button>
                  </div>
                </div>
              )}
            </section>
          )}
        </div>
      )}
    </aside>
  );
}

function File() {
  const ok = useRequireRole(["tuteur", "admin"]);
  const { convs } = useApp();
  const router = useRouter();
  const params = useSearchParams();
  const vue = VUES.some((v) => v.key === params.get("vue")) ? params.get("vue") : "refus";
  const [sel, setSel] = useState(null);
  const live = useLive(() => tutorQueue(vue, convs), [vue, convs.length]);
  const close = useCallback(() => setSel(null), []);
  const cur = VUES.find((v) => v.key === vue);
  if (!ok) return null;
  const list = live.data || [];

  return (
    <Shell route="tuteur-q" title="Questions à traiter">
      <div className={"split " + (sel ? "has-sel" : "")}>
        <div className="scroll">
          <div className="col wide">
            <div className="dash-head">
              <div>
                <h1>Questions à traiter</h1>
                <p className="note">Cliquez sur une question pour voir le détail et agir.</p>
              </div>
              <Live ago={live.ago} error={live.error} onRefresh={live.refresh} />
            </div>
            <nav className="seg" aria-label="Filtrer les questions">
              {VUES.map((v) => (
                <button key={v.key} className={vue === v.key ? "on" : ""} aria-current={vue === v.key ? "page" : undefined}
                  onClick={() => { setSel(null); router.replace("/tuteur/questions?vue=" + v.key); }}>
                  {v.label}{vue === v.key && live.data ? <b>{list.length}</b> : null}
                </button>
              ))}
            </nav>
            {!live.data && !live.error && <div className="sk tall" />}
            {live.data && list.length === 0 && (
              <div className="empty"><IconInbox size={30} /><p>{cur.vide}</p></div>
            )}
            <ul className="qlist">
              {list.map((q) => (
                <li key={q.id}>
                  <button className={"qrow " + (sel === q.id ? "on" : "") + (q.refus ? " is-refus" : "")} onClick={() => setSel(q.id)}>
                    <span className="qdot" aria-hidden="true" />
                    <span className="qtxt">
                      <b>{q.question}</b>
                      <small>{roleLabel(q.role)} · {q.projet} · {quand(q.cree_le)}</small>
                      {q.commentaires?.[0] && <em>« {q.commentaires[0]} »</em>}
                    </span>
                    <span className="qside">
                      {q.traite_le ? <span className={"badge " + (ACTIONS[q.action]?.tone || "")}>{ACTIONS[q.action]?.label || "Traitée"}</span>
                        : q.refus ? <span className="badge warn">Refus</span>
                        : q.pouces_bas ? <span className="badge warn">👎 {q.pouces_bas}</span>
                        : <span className="badge ece">{Math.round(q.confiance * 100)} %</span>}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </div>
        {sel && <Detail id={sel} onClose={close} onDone={live.refresh} />}
      </div>
    </Shell>
  );
}

export default function Page() {
  return <Suspense fallback={null}><File /></Suspense>;
}
