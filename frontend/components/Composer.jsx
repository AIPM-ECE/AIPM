"use client";
import { useEffect, useRef, useState } from "react";
import { useApp } from "@/lib/store";
import { ACCEPT, MAX_FILES, checkFile, fmtSize, isImage } from "@/lib/files";

// Zone de saisie : texte + trombone (photo ou pièce jointe).
export default function Composer({ placeholder, onSend, inputRef }) {
  const { toast } = useApp();
  const [v, setV] = useState("");
  const [files, setFiles] = useState([]); // { id, file, url? }
  const pick = useRef();
  const urls = useRef([]);

  useEffect(() => () => urls.current.forEach((u) => URL.revokeObjectURL(u)), []);

  const add = (list) => {
    const next = [...files];
    for (const f of Array.from(list)) {
      if (next.length >= MAX_FILES) { toast("Maximum " + MAX_FILES + " pièces jointes par message."); break; }
      const err = checkFile(f);
      if (err) { toast(err); continue; }
      const url = isImage(f) ? URL.createObjectURL(f) : null;
      if (url) urls.current.push(url);
      next.push({ id: f.name + f.size + f.lastModified, file: f, url });
    }
    setFiles(next);
    if (pick.current) pick.current.value = "";
  };
  const remove = (id) => setFiles(files.filter((x) => x.id !== id));

  const submit = (e) => {
    e.preventDefault();
    if (!v.trim() && files.length === 0) return;
    onSend(v, files.map((x) => x.file));
    setV("");
    setFiles([]);
  };

  return (
    <div className="composer">
      {files.length > 0 && (
        <ul className="atts" aria-label="Pièces jointes">
          {files.map((x) => (
            <li key={x.id} className="att">
              {x.url ? <img src={x.url} alt="" /> : <span className="ico" aria-hidden="true">📄</span>}
              <span className="nm" title={x.file.name}>{x.file.name}</span>
              <span className="sz">{fmtSize(x.file.size)}</span>
              <button type="button" aria-label={"Retirer " + x.file.name} onClick={() => remove(x.id)}>✕</button>
            </li>
          ))}
        </ul>
      )}
      <form onSubmit={submit}>
        <button type="button" className="clip" aria-label="Joindre une photo ou un fichier" title="Joindre une photo ou un fichier"
          onClick={() => pick.current?.click()}>📎</button>
        <input ref={pick} type="file" hidden multiple accept={ACCEPT} onChange={(e) => add(e.target.files)} />
        <input ref={inputRef} type="text" maxLength={500} autoComplete="off" placeholder={placeholder}
          aria-label="Votre question" value={v} onChange={(e) => setV(e.target.value)} />
        <button type="submit">Envoyer</button>
      </form>
      {files.length > 0 && <p className="hint">Ne joignez pas de données personnelles (noms, adresses, numéros).</p>}
    </div>
  );
}
