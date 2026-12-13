"use client";
import { useEffect, useRef } from "react";
import { useApp } from "@/lib/store";
import { USAGES } from "@/lib/data";
import Shell from "@/components/Shell";
import Composer from "@/components/Composer";
import Logo from "@/components/Logo";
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
    <Shell route="home">
      <div className={"scroll home " + (u ? "picked" : "")} ref={scrollRef}>
        <div className="col">
        <Logo size={46} className="hero-logo" />
        <h1>Bonjour {user.name}, sur quoi avance votre projet ?</h1>
        <Composer hero inputRef={inputRef} onSend={(q, files) => send(q, null, files)}
          placeholder={u ? "Votre question : " + u.title.toLowerCase() + "…" : "Posez votre question de gestion de projet…"} />
        <p className="lead">Ou choisissez un besoin pour une réponse adaptée.</p>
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
      </div>
    </Shell>
  );
}
