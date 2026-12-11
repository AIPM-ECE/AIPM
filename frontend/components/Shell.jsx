"use client";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useApp } from "@/lib/store";
import ThemeToggle from "@/components/ThemeToggle";
import { API_BASE } from "@/lib/config";

function groupLabel(ts) {
  const d = new Date(ts), now = new Date();
  const day = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
  const diff = Math.round((day(now) - day(d)) / 86400000);
  return diff <= 0 ? "AUJOURD'HUI" : diff === 1 ? "HIER" : "PLUS ANCIEN";
}

// Comparaison sans accents ni majuscules.
const norm = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const matches = (c, q) =>
  norm(c.title).includes(q) || c.messages.some((m) => norm(m.text || m.texte).includes(q));

/* Icônes en SVG (couleur = celle du texte, nettes en clair comme en sombre) */
const Svg = ({ children, size = 20 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
    strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{children}</svg>
);
const IconSearch = () => (<Svg><circle cx="10.5" cy="10.5" r="6.5" /><path d="m20 20-4.8-4.8" /></Svg>);
const IconDots = () => (
  <Svg size={18}>
    <circle cx="5" cy="12" r="1.6" fill="currentColor" stroke="none" />
    <circle cx="12" cy="12" r="1.6" fill="currentColor" stroke="none" />
    <circle cx="19" cy="12" r="1.6" fill="currentColor" stroke="none" />
  </Svg>
);
const IconEdit = () => (<Svg size={16}><path d="M12 20h9" /><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z" /></Svg>);
const IconTrash = () => (<Svg size={16}><path d="M3 6h18" /><path d="M8 6V4h8v2" /><path d="m19 6-1 14H6L5 6" /><path d="M10 11v6M14 11v6" /></Svg>);
const IconClose = () => (<Svg size={16}><path d="M18 6 6 18M6 6l12 12" /></Svg>);

function Side({ route, curId }) {
  const { user, convs, logout, setMenuOpen, setUsage, toast, deleteConv, renameConv } = useApp();
  const router = useRouter();
  const go = (to) => { setMenuOpen(false); router.push(to); };
  const [searching, setSearching] = useState(false);
  const [query, setQuery] = useState("");
  const [confirmId, setConfirmId] = useState(null); // suppression à confirmer
  const [menuId, setMenuId] = useState(null);       // menu « ⋯ » ouvert
  const [renameId, setRenameId] = useState(null);   // renommage en cours
  const [renameVal, setRenameVal] = useState("");
  const asideRef = useRef();

  // Ferme le menu « ⋯ » au clic ailleurs ou avec Échap.
  useEffect(() => {
    if (!menuId) return;
    const onDown = (e) => { if (!e.target.closest?.(".cmenu, .dots")) setMenuId(null); };
    const onKey = (e) => e.key === "Escape" && setMenuId(null);
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("mousedown", onDown); document.removeEventListener("keydown", onKey); };
  }, [menuId]);

  const q = norm(query.trim());
  const list = q ? convs.filter((c) => matches(c, q)) : convs;

  const closeSearch = () => { setSearching(false); setQuery(""); };
  const remove = (id) => {
    deleteConv(id);
    setConfirmId(null);
    toast("Conversation supprimée.");
    if (id === curId) { setUsage(null); go("/"); }
  };
  const startRename = (c) => { setMenuId(null); setRenameId(c.id); setRenameVal(c.title); };
  const finishRename = (save) => {
    if (save && renameVal.trim()) { renameConv(renameId, renameVal); toast("Conversation renommée."); }
    setRenameId(null);
  };

  let last = "";
  return (
    <aside className="side" aria-label="Menu et historique" ref={asideRef}>
      <div className="brand"><img src="/assets/symbole.png" alt="" /><b>AIPM</b></div>
      <div className="newrow">
        <button className="btn" onClick={() => { setUsage(null); go("/"); }}>+ Nouvelle conversation</button>
        <button className={"searchbtn " + (searching ? "on" : "")} aria-label="Rechercher dans les conversations" aria-expanded={searching} title="Rechercher"
          onClick={() => (searching ? closeSearch() : setSearching(true))}><IconSearch /></button>
      </div>
      {searching && (
        <div className="searchbox">
          <span className="si" aria-hidden="true"><IconSearch /></span>
          <input type="text" autoFocus value={query} onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Escape" && closeSearch()}
            placeholder="Rechercher…" aria-label="Rechercher dans les conversations" />
          <button type="button" className="sx" aria-label="Fermer la recherche" onClick={closeSearch}><IconClose /></button>
        </div>
      )}
      <button className={"mi " + (route === "sources" ? "on" : "")} onClick={() => go("/sources")}>Mes sources</button>
      <button className="mi" onClick={() => toast("Le glossaire : bientôt disponible.")}>Glossaire</button>
      <button className="mi" onClick={() => toast("L'aide : bientôt disponible.")}>Aide</button>
      {convs.length === 0 && <div className="tag" style={{ padding: "8px 12px" }}>Aucune conversation pour l'instant.</div>}
      {convs.length > 0 && list.length === 0 && <div className="tag" style={{ padding: "8px 12px" }}>Aucun résultat pour « {query.trim()} ».</div>}
      {list.map((c) => {
        const g = groupLabel(c.ts);
        const head = g !== last; last = g;
        return (
          <div key={c.id}>
            {head && <div className="grp">{g}</div>}
            {confirmId === c.id ? (
              <div className="hrow confirm" role="alertdialog" aria-label="Confirmer la suppression">
                <span>Supprimer ?</span>
                <button className="yes" onClick={() => remove(c.id)}>Oui</button>
                <button onClick={() => setConfirmId(null)}>Non</button>
              </div>
            ) : renameId === c.id ? (
              <div className="hrow renaming">
                <input type="text" autoFocus maxLength={60} value={renameVal} aria-label="Nouveau nom de la conversation"
                  onChange={(e) => setRenameVal(e.target.value)} onFocus={(e) => e.target.select()}
                  onKeyDown={(e) => { if (e.key === "Enter") finishRename(true); if (e.key === "Escape") finishRename(false); }}
                  onBlur={() => finishRename(true)} />
              </div>
            ) : (
              <div className={"hrow " + (c.id === curId ? "on " : "") + (menuId === c.id ? "menu-open" : "")}>
                <button className="hi" title={c.title} onClick={() => go("/c?id=" + c.id)}>{c.title}</button>
                <button className="dots" aria-label={"Options de la conversation : " + c.title} aria-haspopup="menu" aria-expanded={menuId === c.id}
                  onClick={() => setMenuId(menuId === c.id ? null : c.id)}><IconDots /></button>
                {menuId === c.id && (
                  <div className="cmenu" role="menu">
                    <button role="menuitem" onClick={() => startRename(c)}><IconEdit /> Renommer</button>
                    <button role="menuitem" className="danger" onClick={() => { setMenuId(null); setConfirmId(c.id); }}><IconTrash /> Supprimer</button>
                  </div>
                )}
              </div>
            )}
          </div>
        );
      })}
      <ThemeToggle variant="side" />
      <div className="user">
        <div className="av">{user.name.charAt(0).toUpperCase()}</div>
        <div>{user.name}<small><button className="out" onClick={logout}>Se déconnecter</button></small></div>
      </div>
    </aside>
  );
}

export default function Shell({ route, curId, composer, children }) {
  const { menuOpen, setMenuOpen, setUsage } = useApp();
  const router = useRouter();
  return (
    <div className={"layout " + (menuOpen ? "open" : "")}>
      <Side route={route} curId={curId} />
      <div className="scrim" onClick={() => setMenuOpen(false)} />
      <main className="main">
        <div className="topbar">
          <button aria-label="Ouvrir le menu" onClick={() => setMenuOpen(!menuOpen)}>☰</button>
          <img src="/assets/symbole.png" alt="" /><b>AIPM</b>
          <button aria-label="Nouvelle conversation" onClick={() => { setUsage(null); router.push("/"); }}>＋</button>
        </div>
        {!API_BASE && <div className="demo">Mode démo : réponses d'exemple, non issues de l'indexation réelle des sources.</div>}
        {children}
        {composer}
      </main>
    </div>
  );
}
