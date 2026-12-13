"use client";
import { useEffect, useMemo, useState } from "react";
import { fmtSize } from "@/lib/files";
import Logo from "@/components/Logo";
import { IconCopy, IconRedo, IconThumbDown, IconThumbUp, IconTutor } from "@/components/Icons";

// Découpe le texte en blocs (paragraphes, listes) et en morceaux (gras, pastilles [n]).
function inline(text, onCite, active, key = "") {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\[\d+(?:\s*,\s*\d+)*\])/g;
  let last = 0, m, k = 0;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index));
    const tok = m[0];
    if (tok.startsWith("**")) out.push(<strong key={key + k++}>{tok.slice(2, -2)}</strong>);
    else tok.slice(1, -1).split(",").map((x) => +x.trim()).forEach((n) => out.push(
      <button key={key + k++} className={"pin " + (active === n ? "on" : "")} onClick={() => onCite(n)} aria-label={"Source " + n}>{n}</button>
    ));
    last = m.index + tok.length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

function Rich({ text, onCite, active }) {
  const blocks = [];
  let list = null;
  text.split("\n").forEach((line, i) => {
    const ol = line.match(/^\s*(\d+)[.)]\s+(.*)/), ul = line.match(/^\s*[-•*]\s+(.*)/);
    if (ol || ul) {
      const type = ol ? "ol" : "ul";
      if (!list || list.type !== type) { list = { type, items: [] }; blocks.push(list); }
      list.items.push(ol ? ol[2] : ul[1]);
    } else {
      list = null;
      if (line.trim()) blocks.push({ type: "p", text: line });
    }
  });
  return blocks.map((b, i) =>
    b.type === "p" ? <p key={i}>{inline(b.text, onCite, active, i + "-")}</p>
      : b.type === "ol" ? <ol key={i}>{b.items.map((t, j) => <li key={j}>{inline(t, onCite, active, `${i}-${j}-`)}</li>)}</ol>
      : <ul key={i}>{b.items.map((t, j) => <li key={j}>{inline(t, onCite, active, `${i}-${j}-`)}</li>)}</ul>
  );
}

// La réponse s'écrit mot à mot quand elle vient d'arriver (pas pour l'historique).
function useTyping(text, fresh) {
  const words = useMemo(() => text.split(/(\s+)/), [text]);
  const [n, setN] = useState(fresh ? 0 : words.length);
  useEffect(() => {
    if (!fresh || window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) { setN(words.length); return; }
    let i = 0;
    const id = setInterval(() => { i += 3; setN(Math.min(i, words.length)); if (i >= words.length) clearInterval(id); }, 28);
    return () => clearInterval(id);
  }, [words, fresh]);
  return { shown: words.slice(0, n).join(""), done: n >= words.length };
}

export default function Message({ m, fresh, active, onCite, onUp, onDown, onTutor, onReformulate, onRegenerate, onCopy }) {
  if (m.role === "user")
    return (
      <div className="q">
        {m.text && <div>{m.text}</div>}
        {m.attachments?.length > 0 && (
          <ul className="qatts">
            {m.attachments.map((a, i) => (
              <li key={i}>{(a.type || "").startsWith("image/") ? "🖼️" : "📄"} {a.nom} <small>{fmtSize(a.taille)}</small></li>
            ))}
          </ul>
        )}
      </div>
    );
  if (m.refus) return <Refus m={m} onTutor={onTutor} onReformulate={onReformulate} />;
  return <Answer m={m} fresh={fresh} active={active} onCite={onCite} onUp={onUp} onDown={onDown} onTutor={onTutor} onRegenerate={onRegenerate} onCopy={onCopy} />;
}

function Refus({ m, onTutor, onReformulate }) {
  return (
    <div className="refus">
      <Logo size={22} className="ai" />
      <b>Je ne peux pas répondre à cette question.</b>
      <div>{m.texte || "Elle sort du cadre de la gestion de projet, ou je n'ai pas trouvé de source fiable parmi les documents validés. Je préfère ne pas inventer."}</div>
      <div className="row">
        <button className="btn" onClick={onTutor}>Demander au tuteur</button>
        <button className="btn o" onClick={onReformulate}>Reformuler ma question</button>
      </div>
    </div>
  );
}

function Answer({ m, fresh, active, onCite, onUp, onDown, onTutor, onRegenerate, onCopy }) {
  const { shown, done } = useTyping(m.texte || "", fresh);
  const prat = m.etiquette === "Bonne pratique générale";
  const conf = m.confiance == null ? null : Math.round(m.confiance * 100);
  const nb = m.citations?.length || 0;
  return (
    <div className="a">
      <Logo size={22} className="ai" />
      <div className="meta">
        {m.etiquette && <span className={"badge " + (prat ? "prat" : "ece")}>{prat ? "Bonne pratique générale" : "Règle ECE"}</span>}
        {conf != null && (
          <span className="conf" title="Correspondance entre votre question et les passages trouvés">
            Confiance <span className="cbar"><i style={{ width: conf + "%" }} /></span> {conf} %
          </span>
        )}
        <span className="conf">{nb} source{nb > 1 ? "s" : ""}{m.duree ? ` · ${m.duree.toFixed(1).replace(".", ",")} s` : ""}</span>
      </div>
      <div className={"txt rich " + (done ? "" : "typing-cur")}><Rich text={shown} onCite={onCite} active={active} /></div>
      {done && nb > 0 && (
        <div className="chipsrc">
          {m.citations.map((s) => (
            <button key={s.numero} className={active === s.numero ? "on" : ""} onClick={() => onCite(s.numero)}>
              {s.numero} · {s.document}
            </button>
          ))}
        </div>
      )}
      {done && (
        <div className="fb">
          <button onClick={onCopy}><IconCopy size={15} /> Copier</button>
          <button className={m.fb === "up" ? "sel" : ""} onClick={onUp} aria-pressed={m.fb === "up"}><IconThumbUp size={15} /> Utile</button>
          <button className={m.fb === "down" ? "sel" : ""} onClick={onDown} aria-pressed={m.fb === "down"}><IconThumbDown size={15} /> À améliorer</button>
          <button onClick={onRegenerate}><IconRedo size={15} /> Régénérer</button>
          <button onClick={onTutor}><IconTutor size={15} /> Demander au tuteur</button>
        </div>
      )}
    </div>
  );
}
