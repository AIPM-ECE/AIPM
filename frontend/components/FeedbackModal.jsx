"use client";
import { useState } from "react";

const REASONS = ["Réponse fausse", "Source manquante", "Pas assez clair", "Hors sujet", "Autre"];

export default function FeedbackModal({ onSend, onCancel }) {
  const [reason, setReason] = useState(REASONS[0]);
  const [comment, setComment] = useState("");
  return (
    <div className="overlay">
      <div className="modal" role="dialog" aria-modal="true" aria-label="Votre avis">
        <h2>Qu'est-ce qui n'allait pas ?</h2>
        <p className="tag">Votre avis est anonyme : ni nom ni e-mail.</p>
        <div className="chips" style={{ justifyContent: "flex-start" }}>
          {REASONS.map((r) => (
            <button key={r} className={"chip " + (r === reason ? "on" : "")} onClick={() => setReason(r)}>{r}</button>
          ))}
        </div>
        <textarea placeholder="Un commentaire (facultatif)…" maxLength={400} value={comment} onChange={(e) => setComment(e.target.value)} />
        <div className="row">
          <button className="btn" onClick={() => onSend(reason, comment.slice(0, 400))}>Envoyer</button>
          <button className="btn o" onClick={onCancel}>Annuler</button>
        </div>
      </div>
    </div>
  );
}
