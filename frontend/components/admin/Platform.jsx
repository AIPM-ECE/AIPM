"use client";
import { useEffect, useState } from "react";
import { useApp } from "@/lib/store";
import { getPlatform, savePlatform } from "@/lib/admin";

export default function Plateforme() {
  const { toast } = useApp();
  const [p, setP] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { getPlatform().then(setP).catch((e) => toast(e.message)); }, [toast]);
  if (!p) return <p className="tag">Chargement…</p>;
  const seuil = p.seuil_confiance ?? 0.79;
  const save = async () => {
    setBusy(true);
    try { setP(await savePlatform(p)); toast("Réglages enregistrés."); } catch (x) { toast(x.message); }
    setBusy(false);
  };
  return (
    <div className="settings">
      <section className="panel">
        <h3>Seuil de confiance</h3>
        <p className="tag">Sous ce score de similarité, AIPM refuse de répondre et renvoie vers le tuteur. Plus haut = plus prudent, plus de refus.</p>
        <div className="range">
          <input type="range" min="0.5" max="0.95" step="0.01" value={seuil} aria-label="Seuil de confiance"
            onChange={(e) => setP({ ...p, seuil_confiance: +e.target.value })} />
          <b>{seuil.toFixed(2)}</b>
        </div>
        <div className="row"><button className="link" onClick={() => setP({ ...p, seuil_confiance: null })}>Revenir à la valeur par défaut (0,79)</button></div>
      </section>
      <section className="panel">
        <h3>Message d'accueil</h3>
        <p className="tag">Affiché sur la page de connexion (rendu d'un jalon, consigne, information).</p>
        <textarea className="fld" rows={3} maxLength={500} value={p.message_accueil} placeholder="Ex. : Revue sponsor le 18/12, pensez à déposer le Project Plan."
          onChange={(e) => setP({ ...p, message_accueil: e.target.value.replace(/[<>]/g, "") })} />
      </section>
      <section className="panel row-between">
        <div><h3>Mode maintenance</h3><p className="tag">Les questions sont suspendues pour tous, sauf les admins.</p></div>
        <button className={"switch " + (p.maintenance ? "on" : "")} role="switch" aria-checked={p.maintenance} aria-label="Mode maintenance"
          onClick={() => setP({ ...p, maintenance: !p.maintenance })}><span className="knob" /></button>
      </section>
      <div className="row end"><button className="btn" onClick={save} disabled={busy}>{busy ? "Enregistrement…" : "Enregistrer"}</button></div>
    </div>
  );
}
