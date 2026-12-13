"use client";
// Données « en direct » : relues toutes les `every` ms, en pause quand l'onglet est caché,
// relues aussitôt quand on y revient.
import { useCallback, useEffect, useRef, useState } from "react";

export function useLive(fetcher, deps = [], every = 10000) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [at, setAt] = useState(null);
  const [now, setNow] = useState(() => Date.now());
  const ref = useRef(fetcher);
  ref.current = fetcher;

  const refresh = useCallback(async () => {
    try {
      const d = await ref.current();
      setData(d);
      setError("");
      setAt(Date.now());
    } catch (e) {
      setError(e.message || "Données indisponibles");
    }
  }, []);

  useEffect(() => {
    refresh();
    let id = setInterval(() => document.visibilityState === "visible" && refresh(), every);
    const tick = setInterval(() => setNow(Date.now()), 1000);
    const onVis = () => document.visibilityState === "visible" && refresh();
    document.addEventListener("visibilitychange", onVis);
    return () => { clearInterval(id); clearInterval(tick); document.removeEventListener("visibilitychange", onVis); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [refresh, every, ...deps]);

  const ago = at == null ? null : Math.max(0, Math.round((now - at) / 1000));
  return { data, error, refresh, ago };
}
