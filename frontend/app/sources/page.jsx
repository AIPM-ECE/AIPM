"use client";
// Sources validées : tout le monde les consulte et les lit ; l'admin en ajoute
// (formats lus par l'ingestion uniquement) et en retire.
import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useRequireUser } from "@/lib/guard";
import { useApp } from "@/lib/store";
import { isAdmin } from "@/lib/roles";
import { API_BASE } from "@/lib/config";
import { deleteSource, listSources, readSource, uploadSource } from "@/lib/suivi";
import Shell from "@/components/Shell";
import { IconArrowLeft, IconClose, IconFile, IconSearch, IconTrash, IconUpload } from "@/components/Icons";

const CATS = { cours: "Cours", consigne: "Consigne", modele: "Modèle" };
const norm = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

function Ajout({ formats, onClose, onAdded }) {
  const { toast } = useApp();
  const [file, setFile] = useState(null);
  const [f, setF] = useState({ titre: "", etiquette: "Règle ECE", categorie: "cours" });
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [drag, setDrag] = useState(false);
  const input = useRef();

  const pick = (x) => {
    if (!x) return;
    const ext = "." + (x.name.split(".").pop() || "").toLowerCase();
    if (!formats.includes(ext)) { setFile(null); return setErr(`« ${x.name} » : format non pris en charge. Formats acceptés : ${formats.join(", ")}.`); }
    if (x.size > 20 * 1024 * 1024) { setFile(null); return setErr("Fichier trop lourd (20 Mo au plus)."); }
    setErr(""); setFile(x);
    if (!f.titre) setF((v) => ({ ...v, titre: x.name.replace(/\.[^.]+$/, "").replace(/_/g, " ") }));
  };
  const submit = async (e) => {
    e.preventDefault();
    if (!file) return setErr("Choisissez un fichier.");
    setBusy(true);
    try {
      const r = await uploadSource(file, f);
      toast(`« ${r.titre} » ${r.statut === "remplacé" ? "mise à jour" : r.statut === "inchangé" ? "déjà à jour" : "ajoutée"}.`);
      onAdded();
    } catch (x) { setErr(x.message); setBusy(false); }
  };

  return (
    <div className="overlay" role="dialog" aria-modal="true" aria-label="Ajouter une source">
      <form className="modal" onSubmit={submit} noValidate>
        <div className="modal-head"><h2>Ajouter une source</h2><button type="button" className="ib" aria-label="Fermer" onClick={onClose}><IconClose /></button></div>
        <button type="button" className={"drop " + (drag ? "on" : "") + (file ? " has" : "")}
          onClick={() => input.current.click()}
          onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
          onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files[0]); }}>
          <IconUpload size={26} />
          {file ? <><b>{file.name}</b><small>{(file.size / 1024).toFixed(0)} Ko · cliquer pour changer</small></>
            : <><b>Déposez le document ici ou cliquez</b><small>Formats acceptés : {formats.join(", ")} · 20 Mo au plus</small></>}
        </button>
        <input ref={input} type="file" hidden accept={formats.join(",")} onChange={(e) => pick(e.target.files[0])} />
        <label className="lbl">Titre cité dans les réponses<input className="fld" maxLength={300} value={f.titre} onChange={(e) => setF({ ...f, titre: e.target.value })} /></label>
        <div className="row2">
          <label className="lbl">Étiquette
            <select className="fld" value={f.etiquette} onChange={(e) => setF({ ...f, etiquette: e.target.value })}>
              <option>Règle ECE</option><option>Bonne pratique générale</option>
            </select>
          </label>
          <label className="lbl">Catégorie
            <select className="fld" value={f.categorie} onChange={(e) => setF({ ...f, categorie: e.target.value })}>
              {Object.entries(CATS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
        </div>
        <p className="tag">{API_BASE ? "Le document est lu, découpé et indexé tout de suite : l'assistant pourra le citer dès la fin de l'envoi." : "Mode démo : la source est ajoutée à la liste mais pas indexée."}</p>
        <div className="err" role="alert">{err}</div>
        <div className="row end"><button type="button" className="btn o" onClick={onClose}>Annuler</button><button className="btn" disabled={busy || !file}>{busy ? "Indexation…" : "Ajouter"}</button></div>
      </form>
    </div>
  );
}

function Lecteur({ id }) {
  const router = useRouter();
  const [s, setS] = useState(null);
  const [err, setErr] = useState("");
  const [q, setQ] = useState("");
  useEffect(() => { readSource(id).then(setS).catch((e) => setErr(e.message)); }, [id]);
  const passages = useMemo(() => (s?.passages || []).filter((p) => !q || norm(p.texte + p.section).includes(norm(q))), [s, q]);
  return (
    <div className="col wide">
      <button className="back" onClick={() => router.push("/sources")}><IconArrowLeft size={16} /> Toutes les sources</button>
      {err && <p className="err">{err}</p>}
      {!s && !err && <div className="sk tall" />}
      {s && (
        <>
          <header className="page-head">
            <div className="srcbadges"><span className={"badge " + (s.etiquette === "Règle ECE" ? "ece" : "prat")}>{s.etiquette}</span><span className="badge prat">{CATS[s.categorie] || s.categorie}</span><span className="ext">{s.type}</span></div>
            <h1 className="page-title">{s.titre}</h1>
            <p className="tag">Version {s.version}{s.ajoutee_le ? ` · ajoutée le ${new Date(s.ajoutee_le).toLocaleDateString("fr-FR")}` : ""}{s.passages?.length ? ` · ${s.passages.length} passages` : ""}</p>
          </header>
          {s.demo ? (
            <div className="banner">Mode démo : le contenu des sources se lit quand l'application est branchée sur l'API (documents indexés).</div>
          ) : (
            <>
              <div className="searchbox"><span className="si"><IconSearch /></span><input type="text" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Chercher dans ce document…" aria-label="Chercher dans ce document" /></div>
              <article className="reader">
                {passages.map((p, i) => (
                  <section key={i}>
                    {(p.section || p.page) && <h3>{p.section}{p.page ? <small> · page {p.page}</small> : null}</h3>}
                    <p>{p.texte}</p>
                  </section>
                ))}
                {passages.length === 0 && <p className="note">Aucun passage ne correspond.</p>}
              </article>
            </>
          )}
        </>
      )}
    </div>
  );
}

function Liste() {
  const { user, toast } = useApp();
  const router = useRouter();
  const admin = isAdmin(user);
  const [d, setD] = useState(null);
  const [q, setQ] = useState("");
  const [cat, setCat] = useState("");
  const [adding, setAdding] = useState(false);
  const [confirm, setConfirm] = useState(null);
  const load = useCallback(() => listSources().then(setD).catch((e) => toast(e.message)), [toast]);
  useEffect(() => { load(); }, [load]);
  const list = (d?.sources || []).filter((s) => (!cat || s.categorie === cat) && norm(s.titre).includes(norm(q)));
  const ece = (d?.sources || []).filter((s) => s.etiquette === "Règle ECE").length;

  const remove = async (s) => {
    try { await deleteSource(s.id); toast(`« ${s.titre} » retirée.`); setConfirm(null); load(); } catch (e) { toast(e.message); }
  };

  return (
    <div className="col wide">
      <div className="dash-head">
        <div>
          <h1>{admin ? "Sources" : "Sources validées"}</h1>
          <p className="note">Les seuls documents que l'assistant a le droit de citer. {d ? `${d.sources.length} sources · ${ece} règles ECE.` : ""}</p>
        </div>
        {admin && d && <button className="btn" onClick={() => setAdding(true)}><IconUpload size={16} /> Ajouter une source</button>}
      </div>
      <div className="toolbar">
        <div className="searchbox grow"><span className="si"><IconSearch /></span>
          <input type="text" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Rechercher une source…" aria-label="Rechercher une source" /></div>
        <div className="chips">
          <button className={"chip " + (!cat ? "on" : "")} onClick={() => setCat("")}>Toutes</button>
          {Object.entries(CATS).map(([k, v]) => <button key={k} className={"chip " + (cat === k ? "on" : "")} onClick={() => setCat(cat === k ? "" : k)}>{v}</button>)}
        </div>
      </div>
      {!d && <div className="sk tall" />}
      <div className="srcgrid">
        {list.map((s) => (
          <div key={s.id} className="srccard">
            <button className="srcopen" onClick={() => router.push("/sources?id=" + s.id)}>
              <span className="srcicon"><IconFile size={20} /><i>{s.type}</i></span>
              <span className="srcbody">
                <b>{s.titre}</b>
                <small>{CATS[s.categorie] || s.categorie} · v{s.version}{s.passages != null ? ` · ${s.passages} passages` : ""}{s.statut && s.statut !== "Validée" ? ` · ${s.statut}` : ""}</small>
              </span>
              <span className={"badge " + (s.etiquette === "Règle ECE" ? "ece" : "prat")}>{s.etiquette === "Règle ECE" ? "ECE" : "Pratique"}</span>
            </button>
            {admin && (confirm === s.id ? (
              <div className="srcconfirm" role="alertdialog" aria-label="Confirmer le retrait">
                <span>Retirer ? L'assistant ne la citera plus.</span>
                <button className="yes" onClick={() => remove(s)}>Retirer</button><button onClick={() => setConfirm(null)}>Annuler</button>
              </div>
            ) : (
              <button className="srcdel" aria-label={"Retirer " + s.titre} title="Retirer la source" onClick={() => setConfirm(s.id)}><IconTrash size={16} /></button>
            ))}
          </div>
        ))}
      </div>
      {d && list.length === 0 && <p className="note">Aucune source ne correspond.</p>}
      {adding && <Ajout formats={d.formats} onClose={() => setAdding(false)} onAdded={() => { setAdding(false); load(); }} />}
    </div>
  );
}

function SourcesPage() {
  const ok = useRequireUser();
  const id = useSearchParams().get("id");
  if (!ok) return null;
  return (
    <Shell route="sources" title="Sources">
      <div className="scroll">{id ? <Lecteur id={id} /> : <Liste />}</div>
    </Shell>
  );
}

export default function Page() {
  return <Suspense fallback={null}><SourcesPage /></Suspense>;
}
