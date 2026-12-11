import { fmtSize } from "@/lib/files";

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
      <div>
        {m.etiquette && (
          <span className={"badge " + (prat ? "prat" : "ece")}>
            {prat ? "Pratique · bonne pratique générale" : "ECE · règle de l'école"}
          </span>
        )}
        {level && <span className="conf">Confiance {level}</span>}
      </div>
      <div style={{ whiteSpace: "pre-line" }}>{m.texte}</div>
      {m.citations?.length > 0 && (
        <div className="src"><b>Sources</b>
          <ul>{m.citations.map((s) => (
            <li key={s.numero}><b>[{s.numero}]</b> {s.document}{s.section ? " · " + s.section : ""}</li>
          ))}</ul>
        </div>
      )}
      <div className="fb">
        <button className={m.fb === "up" ? "sel" : ""} onClick={onUp}>👍 Utile</button>
        <button className={m.fb === "down" ? "sel" : ""} onClick={onDown}>👎 À améliorer</button>
        <button onClick={onTutor}>Demander au tuteur</button>
      </div>
    </div>
  );
}
