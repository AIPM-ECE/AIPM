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
    const debut = performance.now();
    try {
      const pieces = await Promise.all(files.map(toPayload));
      const r = await askAgent(text || "Peux-tu analyser les pièces jointes ?", user.role || "membre", pieces);
      addMessage(convId, { role: "agent", ...r, duree: (performance.now() - debut) / 1000 });
    } catch {
      addMessage(convId, { role: "agent", refus: true, texte: "" });
      toast("L'agent n'est pas joignable pour le moment.");
    }
    setPendingId(null);
    setUsage(null);
  };
}

// Régénère la réponse n° i d'une conversation en reposant la question qui la précède.
export function useRegenerate() {
  const { user, convs, pendingId, setPendingId, replaceMessage, toast } = useApp();
  return async (convId, i) => {
    const c = convs.find((x) => x.id === convId);
    const q = c?.messages[i - 1];
    if (!q || pendingId) return;
    setPendingId(convId);
    const debut = performance.now();
    try {
      const r = await askAgent(q.text || "Peux-tu analyser les pièces jointes ?", user.role || "membre", []);
      replaceMessage(convId, i, { role: "agent", ...r, duree: (performance.now() - debut) / 1000 });
    } catch {
      toast("L'agent n'est pas joignable pour le moment.");
    }
    setPendingId(null);
  };
}
