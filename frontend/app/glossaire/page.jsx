"use client";
import { useMemo, useState } from "react";
import { useRequireUser } from "@/lib/guard";
import { useSend } from "@/lib/useSend";
import { TERMES, THEMES } from "@/lib/glossaire";
import Shell from "@/components/Shell";
import { IconSearch } from "@/components/Icons";

const norm = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

export default function GlossairePage() {
  const ok = useRequireUser();
  const send = useSend();
  const [q, setQ] = useState("");
  const [th, setTh] = useState("");
  const list = useMemo(() => TERMES
    .filter((x) => (!th || x.th === th) && norm(x.t + " " + x.en + " " + x.d).includes(norm(q)))
    .sort((a, b) => a.t.localeCompare(b.t, "fr")), [q, th]);
  if (!ok) return null;
  let last = "";
  return (
    <Shell route="glossaire" title="Glossaire">
      <div className="scroll">
        <div className="col wide">
          <div className="dash-head">
            <div>
              <h1>Glossaire</h1>
              <p className="note">{TERMES.length} termes du cours de gestion de projet, en français et en anglais.</p>
            </div>
          </div>
          <div className="toolbar">
            <div className="searchbox grow"><span className="si"><IconSearch /></span>
              <input type="text" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Chercher un terme (FR ou EN)…" aria-label="Chercher un terme" autoFocus /></div>
          </div>
          <div className="chips">
            <button className={"chip " + (!th ? "on" : "")} onClick={() => setTh("")}>Tous</button>
            {Object.entries(THEMES).map(([k, v]) => <button key={k} className={"chip " + (th === k ? "on" : "")} onClick={() => setTh(th === k ? "" : k)}>{v}</button>)}
          </div>
          <dl className="glossary">
            {list.map((x) => {
              const l = norm(x.t).charAt(0).toUpperCase();
              const head = l !== last; last = l;
              return (
                <div key={x.t} className="gterm">
                  {head && <span className="gletter" aria-hidden="true">{l}</span>}
                  <dt><b>{x.t}</b><small>{x.en} · {THEMES[x.th]}</small></dt>
                  <dd>{x.d}</dd>
                  <button className="link" onClick={() => send(`Explique-moi « ${x.t} » avec un exemple pour notre projet.`)}>Demander à AIPM →</button>
                </div>
              );
            })}
          </dl>
          {list.length === 0 && <p className="note">Aucun terme ne correspond. Posez la question à l'assistant.</p>}
        </div>
      </div>
    </Shell>
  );
}
