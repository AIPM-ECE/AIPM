// Thème : "auto" (suit le système), "light" ou "dark". Choix mémorisé dans le navigateur.
export const THEME_KEY = "aipm.theme";
export const MODES = ["auto", "light", "dark"];

export function readMode() {
  try {
    const m = localStorage.getItem(THEME_KEY);
    return MODES.includes(m) ? m : "auto";
  } catch {
    return "auto";
  }
}

export function resolveTheme(mode) {
  if (mode === "light" || mode === "dark") return mode;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export function applyMode(mode) {
  document.documentElement.dataset.theme = resolveTheme(mode);
}

// Exécuté avant l'affichage (dans <head>) pour éviter un flash de thème clair.
export const NO_FLASH_SCRIPT =
  '(function(){try{var m=localStorage.getItem("' + THEME_KEY + '")||"auto";' +
  'var d=m==="dark"||(m==="auto"&&window.matchMedia("(prefers-color-scheme: dark)").matches);' +
  'document.documentElement.dataset.theme=d?"dark":"light"}catch(e){}})();';
