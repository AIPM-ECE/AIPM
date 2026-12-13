"use client";
import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useApp } from "@/lib/store";
import ThemeToggle from "@/components/ThemeToggle";
import Logo from "@/components/Logo";
import { IconSearch, IconDots, IconEdit, IconTrash, IconClose, IconMenu, IconNew, IconBook, IconFile, IconHelp, IconChat, IconGrid, IconInbox, IconUsers, IconSliders } from "@/components/Icons";
import { isAdmin, isTutor, roleLabel } from "@/lib/roles";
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

function Item({ to, on, icon, label, go }) {
  return <button className={"mi " + (on ? "on" : "")} aria-current={on ? "page" : undefined} onClick={() => go(to)}>{icon} {label}</button>;
}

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
      <div className="brand"><Logo size={26} /><b>AIPM</b></div>
      <div className="newrow">
        <button className="newchat" onClick={() => { setUsage(null); go("/"); }}><IconNew /> Nouvelle conversation</button>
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
      <nav className="nav" aria-label="Navigation">
        {(isAdmin(user) || isTutor(user)) && (
          <button className={"mi " + (route === "home" || route === "chat" ? "on" : "")} onClick={() => go("/")}><IconChat /> Assistant</button>
        )}
        {isAdmin(user) && (
          <>
            <div className="grp">BACK OFFICE</div>
            <Item to="/admin" on={route === "admin"} icon={<IconGrid />} label="Dashboard" go={go} />
            <Item to="/admin/utilisateurs" on={route === "admin-users"} icon={<IconUsers />} label="Utilisateurs" go={go} />
            <Item to="/admin/plateforme" on={route === "admin-plat"} icon={<IconSliders />} label="Plateforme" go={go} />
            <Item to="/sources" on={route === "sources"} icon={<IconFile />} label="Sources" go={go} />
          </>
        )}
        {isTutor(user) && (
          <>
            <div className="grp">ESPACE TUTEUR</div>
            <Item to="/tuteur" on={route === "tuteur"} icon={<IconGrid />} label={isAdmin(user) ? "Dashboard tuteur" : "Dashboard"} go={go} />
            <Item to="/tuteur/questions" on={route === "tuteur-q"} icon={<IconInbox />} label="Questions à traiter" go={go} />
          </>
        )}
        {(isAdmin(user) || isTutor(user)) && <div className="grp">RESSOURCES</div>}
        {!isAdmin(user) && <Item to="/sources" on={route === "sources"} icon={<IconFile />} label="Sources validées" go={go} />}
        <Item to="/glossaire" on={route === "glossaire"} icon={<IconBook />} label="Glossaire" go={go} />
        <Item to="/aide" on={route === "aide"} icon={<IconHelp />} label="Aide" go={go} />
      </nav>
      {convs.length > 0 && <div className="grp">CONVERSATIONS</div>}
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
      <div className="ece-row"><span className="ece-logo"><img src="/assets/logo-ece.svg" alt="ECE Engineering School" /></span><span>Projet ECE</span></div>
      <div className="user">
        <div className="av">{user.name.charAt(0).toUpperCase()}</div>
        <div className="who">{user.name}<small>{roleLabel(user.role)} · <button className="out" onClick={logout}>Se déconnecter</button></small></div>
      </div>
    </aside>
  );
}

export default function Shell({ route, curId, title, composer, children }) {
  const { menuOpen, setMenuOpen, setUsage } = useApp();
  const router = useRouter();
  return (
    <div className={"layout " + (menuOpen ? "open" : "")}>
      <Side route={route} curId={curId} />
      <div className="scrim" onClick={() => setMenuOpen(false)} />
      <main className="main">
        <header className="topbar">
          <button className="ib only-m" aria-label="Ouvrir le menu" onClick={() => setMenuOpen(!menuOpen)}><IconMenu size={20} /></button>
          <div className="crumb"><b>AIPM</b>{title && <span>· {title}</span>}</div>
          <ThemeToggle />
          <button className="ib only-m" aria-label="Nouvelle conversation" onClick={() => { setUsage(null); router.push("/"); }}><IconNew size={19} /></button>
        </header>
        {!API_BASE && <div className="demo">Mode démo : réponses d'exemple, non issues de l'indexation réelle des sources.</div>}
        {children}
        {composer}
      </main>
    </div>
  );
}
