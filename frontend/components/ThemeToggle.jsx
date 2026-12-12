"use client";
import { useEffect, useState } from "react";
import { THEME_KEY, applyMode, readMode, resolveTheme } from "@/lib/theme";
import { IconMoon, IconSun } from "@/components/Icons";

// Interrupteur jour / nuit (soleil · lune). Sans choix enregistré, l'interface suit le système.
// variant="bar" : barre du haut ; variant="corner" : coin de la page de connexion.
export default function ThemeToggle({ variant = "bar" }) {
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
    const run = () => { document.documentElement.dataset.theme = n; };
    // Fondu doux entre les deux modes quand le navigateur le permet.
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (document.startViewTransition && !calm) document.startViewTransition(run);
    else run();
    setMode(n);
    setDark(toDark);
    try { localStorage.setItem(THEME_KEY, n); } catch { /* stockage indisponible */ }
  };

  return (
    <button type="button" role="switch" aria-checked={dark}
      aria-label="Mode nuit" title={dark ? "Passer en mode jour" : "Passer en mode nuit"}
      className={"daynight " + (variant === "corner" ? "corner" : "")} onClick={() => set(!dark)}>
      <span className={"opt " + (dark ? "" : "on")}><IconSun size={15} /></span>
      <span className={"opt " + (dark ? "on" : "")}><IconMoon size={15} /></span>
    </button>
  );
}
