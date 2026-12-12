import { fmtSize } from "@/lib/files";
import Logo from "@/components/Logo";
import { IconThumbUp, IconThumbDown, IconTutor } from "@/components/Icons";

export default function Message({ m, onUp, onDown, onTutor, onReformulate }) {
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
  if (m.refus)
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
  const prat = m.etiquette === "Bonne pratique générale";
  const c = m.confiance;
  const level = c == null ? null : c >= 0.8 ? "élevée" : c >= 0.6 ? "moyenne" : "faible";
  return (
    <div className="a">
      <Logo size={22} className="ai" />
      <div className="meta">
        {m.etiquette && (
          <span className={"badge " + (prat ? "prat" : "ece")}>
            {prat ? "Bonne pratique générale" : "Règle ECE"}
          </span>
        )}
        {level && <span className="conf">Confiance {level}</span>}
      </div>
      <div className="txt">{m.texte}</div>
      {m.citations?.length > 0 && (
        <div className="src"><b>Sources</b>
          <ul>{m.citations.map((s) => (
            <li key={s.numero}><span className="n">{s.numero}</span><span><b>{s.document}</b>{s.section && <small>{s.section}</small>}</span></li>
          ))}</ul>
        </div>
      )}
      <div className="fb">
        <button className={m.fb === "up" ? "sel" : ""} onClick={onUp}><IconThumbUp size={15} /> Utile</button>
        <button className={m.fb === "down" ? "sel" : ""} onClick={onDown}><IconThumbDown size={15} /> À améliorer</button>
        <button onClick={onTutor}><IconTutor size={15} /> Demander au tuteur</button>
      </div>
    </div>
  );
}
