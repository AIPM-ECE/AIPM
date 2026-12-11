"use client";
import { useEffect, useRef } from "react";
import { useApp } from "@/lib/store";
import { USAGES } from "@/lib/data";
import Shell from "@/components/Shell";
import Composer from "@/components/Composer";
import { useSend } from "@/lib/useSend";
import { useRequireUser } from "@/lib/guard";

export default function Home() {
  const ok = useRequireUser();
  const { user, usage, setUsage } = useApp();
  const send = useSend();
  const inputRef = useRef();
  const scrollRef = useRef();
  const u = USAGES.find((x) => x.key === usage) || null;

  // Après un choix, on remonte en haut pour que les nouvelles options soient visibles tout de suite.
  useEffect(() => { if (usage) scrollRef.current?.scrollTo({ top: 0 }); }, [usage]);

  if (!ok) return null;
  return (
    <Shell route="home" composer={
      <Composer inputRef={inputRef} onSend={(q, files) => send(q, null, files)}
        placeholder={u ? "Votre question : " + u.title.toLowerCase() + "…" : "Ou posez directement votre question sur la gestion de projet…"} />
    }>
      <div className={"scroll home " + (u ? "picked" : "")} ref={scrollRef}>
        <h1>Que voulez-vous gérer aujourd'hui, {user.name} ?</h1>
        <p className="lead">Choisissez votre besoin pour une réponse adaptée, ou « Autre chose » pour écrire librement.</p>
        <div className="grid">
          {USAGES.map((x) => (
            <button key={x.key} className={"tile " + (x.other ? "other " : "") + (usage === x.key ? "on" : "")}
              aria-pressed={usage === x.key}
              onClick={() => { setUsage(usage === x.key ? null : x.key); if (usage !== x.key) inputRef.current?.focus(); }}>
              {x.title}<small>{x.sub}</small>
            </button>
          ))}
        </div>
        {u && (
          <div className="picked-area">
            <button type="button" className="back" onClick={() => setUsage(null)}>← Changer de besoin</button>
            {u.examples.length > 0 ? (
              <>
                <p className="ex-title">Exemples de questions</p>
                <div className="chips">
                  {u.examples.map((e) => <button key={e} className="chip" onClick={() => send(e, null)}>{e}</button>)}
                </div>
              </>
            ) : (
              <p className="ex-title">Écrivez votre question dans la zone ci-dessous.</p>
            )}
          </div>
        )}
      </div>
    </Shell>
  );
}
