"use client";
import { Suspense, useEffect, useMemo, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useRequireUser } from "@/lib/guard";
import { useApp } from "@/lib/store";
import { USAGES } from "@/lib/data";
import Shell from "@/components/Shell";
import Composer from "@/components/Composer";
import Message from "@/components/Message";
import Thinking from "@/components/Thinking";
import FeedbackModal from "@/components/FeedbackModal";
import { IconClose } from "@/components/Icons";
import { useRegenerate, useSend } from "@/lib/useSend";
import { sendFeedback } from "@/lib/api";

// Volet « Sources citées » (à droite sur ordinateur, en feuille du bas sur téléphone)
function SourcesPanel({ msg, active, onPick, onClose, sheet }) {
  const refs = useRef({});
  useEffect(() => { refs.current[active]?.scrollIntoView({ block: "nearest", behavior: "smooth" }); }, [active]);
  return (
    <aside className={"srcpanel " + (sheet ? "sheet" : "")} aria-label="Sources citées">
      <div className="sp-head"><b>Sources citées</b>{sheet && <button className="ib" aria-label="Fermer" onClick={onClose}><IconClose /></button>}</div>
      {!msg ? <p className="note">Les sources de la réponse s'affichent ici. Cliquez sur une pastille numérotée pour voir le passage.</p> : (
        <ol>
          {msg.citations.map((s) => (
            <li key={s.numero} ref={(el) => (refs.current[s.numero] = el)}>
              <button className={"spcard " + (active === s.numero ? "on" : "")} onClick={() => onPick(s.numero)}>
                <b>{s.numero}. {s.document}</b>
                <small>{[s.section, s.page ? `page ${s.page}` : null].filter(Boolean).join(" · ") || "Source validée"}{msg.etiquette ? ` · ${msg.etiquette === "Règle ECE" ? "Règle ECE" : "Pratique"}` : ""}</small>
                {s.extrait && <q>{s.extrait.length > 220 ? s.extrait.slice(0, 220) + "…" : s.extrait}</q>}
              </button>
            </li>
          ))}
        </ol>
      )}
    </aside>
  );
}

function Chat() {
  const ok = useRequireUser();
  const router = useRouter();
  const id = useSearchParams().get("id");
  const { convs, setMessageFb, addFeedback, toast, pendingId } = useApp();
  const pending = pendingId === id;
  const [modal, setModal] = useState(null); // index du message noté négativement
  const [sel, setSel] = useState({ i: null, n: null }); // réponse et pastille choisies
  const [sheet, setSheet] = useState(false);
  const send = useSend();
  const regenerate = useRegenerate();
  const inputRef = useRef();
  const scrollRef = useRef();
  const c = convs.find((x) => x.id === id);
  const n = c?.messages.length || 0;

  useEffect(() => {
    const s = scrollRef.current;
    if (s) s.scrollTop = s.scrollHeight;
  }, [n, pending]);
  useEffect(() => { setSel({ i: null, n: null }); }, [id]);
  useEffect(() => { if (ok && !c) router.replace("/"); }, [ok, c, router]);

  // Réponse dont on montre les sources : celle choisie, sinon la dernière qui en a
  const shownIndex = useMemo(() => {
    if (!c) return null;
    if (sel.i != null && c.messages[sel.i]?.citations?.length) return sel.i;
    for (let k = c.messages.length - 1; k >= 0; k--) if (c.messages[k].role === "agent" && c.messages[k].citations?.length) return k;
    return null;
  }, [c, sel.i]);

  if (!ok || !c) return null;
  const u = USAGES.find((x) => x.key === c.usage) || USAGES[USAGES.length - 1];
  const cite = (i) => (num) => { setSel({ i, n: num }); if (window.matchMedia("(max-width: 1099px)").matches) setSheet(true); };
  const tutor = (i, m) => {
    if (m.refus) { toast("Votre tuteur voit déjà cette question dans sa file (anonyme)."); return; }
    setMessageFb(id, i, "down", "Demande d'avis du tuteur");
    sendFeedback(m.message_id, -1, "Demande d'avis du tuteur").catch(() => {});
    toast("Question transmise à votre tuteur, sans votre nom.");
  };
  const copy = async (m) => {
    try { await navigator.clipboard.writeText((m.texte || "").replace(/\s*\[\d+(?:\s*,\s*\d+)*\]/g, "")); toast("Réponse copiée."); }
    catch { toast("Copie impossible dans ce navigateur."); }
  };
  const lastAgent = c.messages.length - 1;
  const msg = shownIndex != null ? c.messages[shownIndex] : null;

  return (
    <Shell route="chat" curId={id} title={u.title} composer={
      <Composer inputRef={inputRef} placeholder="Répondre à AIPM…" onSend={(q, files) => send(q, id, files)} />
    }>
      <div className="chatwrap">
        <div className="scroll" ref={scrollRef}>
          <div className="col">
            {c.messages.map((m, i) => (
              <Message key={i + ":" + (m.ts || 0)} m={m}
                fresh={i === lastAgent && m.role === "agent" && Date.now() - (m.ts || 0) < 6000}
                active={shownIndex === i ? sel.n : null}
                onCite={cite(i)}
                onUp={() => {
                  setMessageFb(id, i, "up"); addFeedback({ vote: "up" }); toast("Merci pour votre avis.");
                  sendFeedback(m.message_id, 1).catch(() => {});
                }}
                onDown={() => setModal(i)}
                onTutor={() => tutor(i, m)}
                onCopy={() => copy(m)}
                onRegenerate={() => regenerate(id, i)}
                onReformulate={() => inputRef.current?.focus()} />
            ))}
            {pending && <Thinking />}
          </div>
        </div>
        <SourcesPanel msg={msg} active={sel.n} onPick={(num) => setSel({ i: shownIndex, n: num })} />
        {sheet && msg && (
          <>
            <div className="sheet-scrim" onClick={() => setSheet(false)} />
            <SourcesPanel sheet msg={msg} active={sel.n} onPick={(num) => setSel({ i: shownIndex, n: num })} onClose={() => setSheet(false)} />
          </>
        )}
      </div>
      {modal !== null && (
        <FeedbackModal onCancel={() => setModal(null)}
          onSend={(reason, comment) => {
            const texte = [reason, comment].filter(Boolean).join(" : ");
            setMessageFb(id, modal, "down", texte);
            addFeedback({ vote: "down", reason, comment });
            sendFeedback(c.messages[modal]?.message_id, -1, texte).catch(() => {});
            setModal(null);
            toast("Merci, votre avis a été enregistré.");
          }} />
      )}
    </Shell>
  );
}

// useSearchParams exige une frontière Suspense pour le build statique.
export default function Page() {
  return (
    <Suspense fallback={null}>
      <Chat />
    </Suspense>
  );
}
