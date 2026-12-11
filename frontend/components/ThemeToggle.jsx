"use client";
import { useEffect, useState } from "react";
import { THEME_KEY, applyMode, readMode, resolveTheme } from "@/lib/theme";

// Interrupteur Clair / Sombre. Sans choix enregistré, l'interface suit le système.
// variant="side" : ligne du menu ; variant="corner" : bouton flottant (page de connexion).
export default function ThemeToggle({ variant = "side" }) {
  const [mode, setMode] = useState("auto"); // "auto" | "light" | "dark"
  const [dark, setDark] = useState(false);

  useEffect(() => { setMode(readMode()); }, []);

  useEffect(() => {
    applyMode(mode);
    setDark(resolveTheme(mode) === "dark");
    if (mode !== "auto") return;
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const onChange = () => { applyMode("auto"); setDark(mq.matches); };
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, [mode]);

  const set = (toDark) => {
    const n = toDark ? "dark" : "light";
    setMode(n);
    setDark(toDark); // affichage immédiat de l'interrupteur
    try { localStorage.setItem(THEME_KEY, n); } catch { /* stockage indisponible */ }
  };

  return (
    <div className={"theme-row " + (variant === "corner" ? "theme-corner" : "")}>
      <button type="button" className={"tl " + (!dark ? "on" : "")} onClick={() => set(false)}>☀️ Clair</button>
      <button type="button" role="switch" aria-checked={dark} aria-label="Mode sombre" className="switch" onClick={() => set(!dark)}>
        <span className="knob" />
      </button>
      <button type="button" className={"tl " + (dark ? "on" : "")} onClick={() => set(true)}>🌙 Sombre</button>
    </div>
  );
}
