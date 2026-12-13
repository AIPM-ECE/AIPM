"use client";
// Graphiques en SVG pur (aucune dépendance) aux couleurs de la charte Lumière.
import { useEffect, useId, useRef, useState } from "react";

const reduced = () => typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

// Nombre qui défile jusqu'à sa valeur (et repart de l'ancienne quand elle change)
export function CountUp({ value, decimals = 0, suffix = "" }) {
  const [shown, setShown] = useState(value ?? 0);
  const from = useRef(0);
  useEffect(() => {
    if (value == null) return;
    if (reduced()) { setShown(value); from.current = value; return; }
    const start = performance.now(), a = from.current, b = value, dur = 900;
    let raf;
    const step = (t) => {
      const k = Math.min(1, (t - start) / dur), e = 1 - Math.pow(1 - k, 3);
      setShown(a + (b - a) * e);
      if (k < 1) raf = requestAnimationFrame(step); else from.current = b;
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [value]);
  if (value == null) return <>—</>;
  return <>{shown.toLocaleString("fr-FR", { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}{suffix}</>;
}

// Indicateur « en direct »
export function Live({ ago, error, onRefresh }) {
  return (
    <button className={"live " + (error ? "off" : "")} onClick={onRefresh} title="Actualiser maintenant">
      <i aria-hidden="true" />
      {error ? "Hors ligne · réessayer" : ago == null ? "Connexion…" : ago < 3 ? "En direct · à l'instant" : `En direct · il y a ${ago} s`}
    </button>
  );
}

// Courbe aire : questions par jour, avec les refus en second trait
export function AreaChart({ data, height = 200 }) {
  const gid = useId().replace(/:/g, "");
  const [hover, setHover] = useState(null);
  const W = 640, H = height, P = { l: 28, r: 10, t: 14, b: 24 };
  const max = Math.max(4, ...data.map((d) => d.questions));
  const x = (i) => P.l + (i * (W - P.l - P.r)) / Math.max(1, data.length - 1);
  const y = (v) => H - P.b - (v * (H - P.t - P.b)) / max;
  const path = (k) => data.map((d, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(d[k]).toFixed(1)}`).join("");
  const area = `${path("questions")}L${x(data.length - 1)},${H - P.b}L${x(0)},${H - P.b}Z`;
  const ticks = [0, Math.round(max / 2), max];
  const fmt = (j) => new Date(j + "T12:00").toLocaleDateString("fr-FR", { day: "numeric", month: "short" });
  return (
    <div className="chart" onMouseLeave={() => setHover(null)}>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Questions par jour sur 14 jours">
        <defs>
          <linearGradient id={gid} x1="0" x2="0" y1="0" y2="1">
            <stop offset="0" stopColor="var(--acc)" stopOpacity=".35" />
            <stop offset="1" stopColor="var(--acc)" stopOpacity="0" />
          </linearGradient>
        </defs>
        {ticks.map((t) => (
          <g key={t}>
            <line x1={P.l} x2={W - P.r} y1={y(t)} y2={y(t)} className="gl" />
            <text x={P.l - 8} y={y(t) + 4} className="axis" textAnchor="end">{t}</text>
          </g>
        ))}
        <path d={area} fill={`url(#${gid})`} className="area-fill" />
        <path d={path("questions")} className="line draw" pathLength="1" />
        <path d={path("refus")} className="line refus draw" pathLength="1" />
        {data.map((d, i) => (
          <g key={d.jour}>
            {i % 2 === (data.length - 1) % 2 && <text x={x(i)} y={H - 6} className="axis" textAnchor="middle">{fmt(d.jour)}</text>}
            <rect x={x(i) - 18} y={0} width={36} height={H} fill="transparent" onMouseEnter={() => setHover(i)} />
            {hover === i && <><line x1={x(i)} x2={x(i)} y1={P.t} y2={H - P.b} className="cursor" /><circle cx={x(i)} cy={y(d.questions)} r="5" className="dot" /></>}
          </g>
        ))}
        {data.length > 0 && <circle cx={x(data.length - 1)} cy={y(data[data.length - 1].questions)} r="4.5" className="dot pulse-dot" />}
      </svg>
      {hover != null && (
        <div className="tip" style={{ left: `${(x(hover) / W) * 100}%` }}>
          <b>{fmt(data[hover].jour)}</b>{data[hover].questions} question(s) · {data[hover].refus} refus
        </div>
      )}
      <div className="legend"><span><i className="sw acc" />Questions</span><span><i className="sw warn" />Refus</span></div>
    </div>
  );
}

// Barres verticales (ex. questions par heure aujourd'hui)
export function Bars({ values, labels, height = 120, highlight }) {
  const max = Math.max(1, ...values);
  return (
    <div className="bars" style={{ height }} role="img" aria-label="Répartition">
      {values.map((v, i) => (
        <div key={i} className={"bcol " + (i === highlight ? "now" : "")} title={`${labels?.[i] ?? i} : ${v}`}>
          <span style={{ height: `${(v / max) * 100}%`, animationDelay: `${i * 18}ms` }} />
          {labels && i % 3 === 0 && <small>{labels[i]}</small>}
        </div>
      ))}
    </div>
  );
}

// Anneau de progression (0–100)
export function Ring({ value, label, size = 118, tone = "acc" }) {
  const r = 46, c = 2 * Math.PI * r, v = value == null ? 0 : Math.max(0, Math.min(100, value));
  return (
    <div className="ring" style={{ width: size }}>
      <svg viewBox="0 0 110 110" width={size} height={size} role="img" aria-label={`${label} : ${value == null ? "aucune donnée" : value + " %"}`}>
        <circle cx="55" cy="55" r={r} className="track" />
        <circle cx="55" cy="55" r={r} className={"val " + tone} strokeDasharray={c} strokeDashoffset={c * (1 - v / 100)} transform="rotate(-90 55 55)" />
      </svg>
      <div className="ring-in"><b><CountUp value={value} decimals={value != null && value % 1 ? 1 : 0} suffix={value == null ? "" : " %"} /></b><small>{label}</small></div>
    </div>
  );
}

// Barres horizontales empilées (répartition par rôle, sources citées)
export function HBars({ items, total }) {
  const max = total ?? Math.max(1, ...items.map((i) => i.value));
  return (
    <ul className="hbars">
      {items.map((it, k) => (
        <li key={it.label}>
          <span className="hl">{it.label}</span>
          <span className="ht"><i style={{ width: `${(it.value / max) * 100}%`, animationDelay: `${k * 60}ms` }} /></span>
          <b>{it.value}</b>
        </li>
      ))}
    </ul>
  );
}

// Mini-courbe pour les cartes chiffrées
export function Spark({ values }) {
  if (!values?.length) return null;
  const W = 96, H = 28, max = Math.max(1, ...values);
  const d = values.map((v, i) => `${i ? "L" : "M"}${((i * W) / Math.max(1, values.length - 1)).toFixed(1)},${(H - 2 - (v * (H - 4)) / max).toFixed(1)}`).join("");
  return <svg className="spark" viewBox={`0 0 ${W} ${H}`} aria-hidden="true"><path d={d} pathLength="1" className="draw" /></svg>;
}
