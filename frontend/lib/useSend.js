"use client";
// Envoi d'une question (avec pièces jointes éventuelles) : crée ou réutilise la conversation,
// appelle l'agent, ajoute la réponse.
import { useRouter } from "next/navigation";
import { useApp } from "./store";
import { askAgent } from "./api";
import { meta, toPayload } from "./files";

export function useSend() {
  const { user, usage, setUsage, pendingId, setPendingId, createConv, addMessage, toast } = useApp();
  const router = useRouter();
  return async (text, id, files = []) => {
    text = (text || "").trim();
    if ((!text && files.length === 0) || pendingId) return;
    const title = text || files[0].name;
    const convId = id || createConv(usage, title);
    // L'historique ne garde que nom, type et taille : jamais le contenu des fichiers.
    addMessage(convId, { role: "user", text, attachments: files.map(meta) });
    router.push("/c?id=" + convId);
    setPendingId(convId);
    try {
      const pieces = await Promise.all(files.map(toPayload));
      const r = await askAgent(text || "Peux-tu analyser les pièces jointes ?", user.role || "membre", pieces);
      addMessage(convId, { role: "agent", ...r });
    } catch {
      addMessage(convId, { role: "agent", refus: true, texte: "" });
      toast("L'agent n'est pas joignable pour le moment.");
    }
    setPendingId(null);
    setUsage(null);
  };
}
