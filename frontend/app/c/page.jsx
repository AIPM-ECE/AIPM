"use client";
import { useEffect, useRef, useState } from "react";
import { Suspense } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useRequireUser } from "@/lib/guard";
import { useApp } from "@/lib/store";
import { USAGES } from "@/lib/data";
import Shell from "@/components/Shell";
import Composer from "@/components/Composer";
import Message from "@/components/Message";
import Logo from "@/components/Logo";
import FeedbackModal from "@/components/FeedbackModal";
import { useSend } from "@/lib/useSend";
import { sendFeedback } from "@/lib/api";

function Chat() {
  const ok = useRequireUser();
  const router = useRouter();
  const id = useSearchParams().get("id");
  const { convs, setMessageFb, addFeedback, toast, pendingId } = useApp();
  const pending = pendingId === id;
  const [modal, setModal] = useState(null); // index du message noté négativement
  const send = useSend();
  const inputRef = useRef();
  const scrollRef = useRef();
  const c = convs.find((x) => x.id === id);

  useEffect(() => {
    const s = scrollRef.current;
    if (s) s.scrollTop = s.scrollHeight;
  }, [c?.messages.length, pending]);

  useEffect(() => { if (ok && !c) router.replace("/"); }, [ok, c, router]);
  if (!ok || !c) return null;
  const u = USAGES.find((x) => x.key === c.usage) || USAGES[USAGES.length - 1];

  return (
    <Shell route="chat" curId={id} title={u.title} composer={
      <Composer inputRef={inputRef} placeholder="Posez une autre question…" onSend={(q, files) => send(q, id, files)} />
    }>
      <div className="scroll" ref={scrollRef}>
        <div className="col">
        {c.messages.map((m, i) => (
          <Message key={i} m={m}
            onUp={() => {
              setMessageFb(id, i, "up"); addFeedback({ vote: "up" }); toast("Merci pour votre avis.");
              sendFeedback(m.message_id, 1).catch(() => {});
            }}
            onDown={() => setModal(i)}
            onTutor={() => toast("Demande transmise au tuteur (démo : aucun message réel envoyé).")}
            onReformulate={() => inputRef.current?.focus()} />
        ))}
        {pending && (
          <div className="typing" role="status" aria-live="polite">
            <Logo size={22} className="pulse" />
            <span>AIPM cherche dans les sources…</span>
          </div>
        )}
        </div>
      </div>
      {modal !== null && (
        <FeedbackModal onCancel={() => setModal(null)}
          onSend={(reason, comment) => {
            setMessageFb(id, modal, "down");
            addFeedback({ vote: "down", reason, comment });
            const texte = [reason, comment].filter(Boolean).join(" : ");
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
