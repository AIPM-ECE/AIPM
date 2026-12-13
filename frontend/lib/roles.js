// Rôles de la plateforme (codes du backend → libellés affichés).
export const ROLES = [
  { key: "membre", label: "Membre", desc: "Pose ses questions dans l'espace de son équipe." },
  { key: "chef_de_projet", label: "Chef de projet", desc: "Pilote l'équipe : planning, risques, rapports." },
  { key: "tuteur", label: "Tuteur / sponsor", desc: "Professeur : suit les questions et les refus des équipes." },
  { key: "admin", label: "Admin pédagogique", desc: "Gère les comptes et les réglages de la plateforme." },
];
export const roleLabel = (k) => ROLES.find((r) => r.key === k)?.label || "Membre";
export const isAdmin = (u) => u?.role === "admin";
export const isTutor = (u) => u?.role === "tuteur" || u?.role === "admin";
