"use client";
// Écran de chargement : logo AIPM en 3D (relief par couches), anneaux en orbite,
// jauge de progression, puis éclatement en particules.
// - à l'ouverture ou à l'actualisation : suit le vrai chargement (page, polices, session) ;
// - à chaque changement de page : version courte.
import { useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";
import { useApp } from "@/lib/store";

const COUCHES = 9; // épaisseur du relief

function LogoPlein() {
  return (
    <svg viewBox="0 0 120 120" aria-hidden="true">
      <path d="M28 100 60 20 92 100" fill="none" stroke="currentColor" strokeWidth="15" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M41 72 54 84 80 56" fill="none" stroke="var(--acc)" strokeWidth="12" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export default function Loader() {
  const { ready } = useApp();
  const pathname = usePathname();
  const [phase, setPhase] = useState("load"); // load | burst | off
  const [pct, setPct] = useState(0);
  const [court, setCourt] = useState(false);
  const precedente = useRef(pathname);
  const cible = useRef(0);

  // Progression réelle de l'ouverture : chaque étape terminée fait avancer la jauge
  useEffect(() => {
    const etapes = { dom: false, polices: false, session: false };
    const maj = () => { cible.current = 15 + 85 * (Object.values(etapes).filter(Boolean).length / 3); };
    const domOk = () => { etapes.dom = true; maj(); };
    if (document.readyState === "complete") domOk(); else window.addEventListener("load", domOk, { once: true });
    (document.fonts?.ready || Promise.resolve()).then(() => { etapes.polices = true; maj(); });
    maj();
    const id = setInterval(() => {
      if (ready) { etapes.session = true; maj(); }
      setPct((p) => {
        const c = cible.current;
        const n = p + Math.max(0.6, (c - p) * 0.12); // rattrape la cible en douceur
        return Math.min(c, n);
      });
    }, 30);
    return () => { clearInterval(id); window.removeEventListener("load", domOk); };
  }, [ready]);

  // Fin de chargement : éclatement puis disparition (au moins ~0,9 s pour voir le logo)
  const t0 = useRef(typeof performance !== "undefined" ? performance.now() : 0);
  useEffect(() => {
    if (phase !== "load" || pct < 100) return;
    const reste = Math.max(0, (court ? 380 : 900) - (performance.now() - t0.current));
    const a = setTimeout(() => setPhase("burst"), reste);
    return () => clearTimeout(a);
  }, [pct, phase, court]);
  useEffect(() => {
    if (phase !== "burst") return;
    const b = setTimeout(() => setPhase("off"), 650);
    return () => clearTimeout(b);
  }, [phase]);

  // Changement de page : version courte
  useEffect(() => {
    if (precedente.current === pathname) return; // même page (ou double appel en développement)
    const chat = (x) => x === "/" || x === "/c";
    const deChatAChat = chat(precedente.current) && chat(pathname);
    precedente.current = pathname;
    if (deChatAChat) return; // envoi d'une question : on laisse voir la réflexion de l'assistant
    t0.current = performance.now();
    cible.current = 100;
    setCourt(true); setPct(8); setPhase("load");
  }, [pathname]);

  if (phase === "off") return null;
  const p = Math.round(pct);
  return (
    <div className={"loader " + phase + (court ? " court" : "")} role="progressbar" aria-label="Chargement d'AIPM"
      aria-valuemin={0} aria-valuemax={100} aria-valuenow={p}>
      <div className="ld-scene">
        <div className="ld-orbit o1" /><div className="ld-orbit o2" /><div className="ld-orbit o3" />
        <div className="ld-logo">
          {Array.from({ length: COUCHES }, (_, i) => (
            <div key={i} className={"ld-layer " + (i === 0 ? "front" : "")} style={{ transform: `translateZ(${-i * 1.6}px)`, opacity: i === 0 ? 1 : 0.9 - i * 0.06 }}>
              <LogoPlein />
            </div>
          ))}
        </div>
        <div className="ld-burst" aria-hidden="true">
          {Array.from({ length: 18 }, (_, i) => <i key={i} style={{ "--a": `${i * 20}deg`, "--d": `${90 + (i % 3) * 40}px` }} />)}
        </div>
      </div>
      <div className="ld-gauge">
        <div className="ld-track"><span style={{ width: p + "%" }} /></div>
        <div className="ld-txt"><b>AIPM</b><span>{p < 100 ? "Chargement…" : "Prêt"} {p} %</span></div>
      </div>
    </div>
  );
}
