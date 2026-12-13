// Données statiques du prototype : usages, sources et base d'exemples (mode démo).
// Aucune donnée personnelle ici.

export const USAGES = [
  { key: "planifier", title: "Planifier", sub: "Tâches, planning, échéances",
    examples: ["Comment découper un projet en lots (WBS) ?", "Comment construire un planning réaliste ?"] },
  { key: "reunion", title: "Préparer une réunion", sub: "Ordre du jour, compte rendu",
    examples: ["Comment préparer l'ordre du jour d'une réunion ?", "Que mettre dans un compte rendu de réunion ?"] },
  { key: "risques", title: "Gérer les risques", sub: "Identifier, évaluer, traiter",
    examples: ["Comment rédiger la section risques d'une charte de projet ?", "Comment évaluer un risque ?"] },
  { key: "rapport", title: "Rapport d'avancement", sub: "Statut, délai, budget",
    examples: ["Que contient un rapport d'avancement ?", "Comment présenter le délai et le budget ?"] },
  { key: "autre", title: "Autre chose", sub: "Posez votre question librement", examples: [], other: true }
];

// Liste des sources (extrait de la liste proposée au sponsor).
// S15 à S18 sont citées mais non indexées (droit d'auteur).
export const SOURCES = [
  { id: "S01", doc: "GPM_1 PM Fundamentals, Syllabus", label: "ECE", status: "Validée", version: "v1.0" },
  { id: "S02", doc: "PMF Module 1 : Project Context", label: "ECE", status: "Validée", version: "v1.0" },
  { id: "S03", doc: "PMF Module 2 : Initiation", label: "ECE", status: "Validée", version: "v1.0" },
  { id: "S04", doc: "PMF Module 3 : Requirements, Stakeholders & Communication", label: "ECE", status: "Validée", version: "v1.0" },
  { id: "S05", doc: "PMF Module 4 : Resources & costs", label: "ECE", status: "Validée", version: "v1.0" },
  { id: "S06", doc: "PMF Module 5 : Risk, Communication, Quality", label: "ECE", status: "Validée", version: "v1.0" },
  { id: "S07", doc: "PMF Module 6 : Execution & Monitoring", label: "ECE", status: "Validée", version: "v1.0" },
  { id: "S08", doc: "PMF Module 7 : Change & Closing", label: "ECE", status: "Validée", version: "v1.0" },
  { id: "S09", doc: "Étude de cas ACME RainForest Project", label: "ECE", status: "Validée", version: "v1.0" },
  { id: "S10", doc: "Consignes des rendus PBP (Boostcamp)", label: "ECE", status: "Validée", version: "v1.0" },
  { id: "S11", doc: "Critical Thinking", label: "ECE", status: "Validée", version: "v1.0" },
  { id: "S12", doc: "Good Meetings Practice Document", label: "ECE", status: "Validée", version: "v1.0" },
  { id: "S13", doc: "Modèles du cours PBP", label: "ECE", status: "Validée", version: "v1.0" },
  { id: "S14", doc: "Modèles propres au cours GPM1", label: "ECE", status: "Validée", version: "v1.0" },
  { id: "S15", doc: "PMI, PMBOK Guide, 8e édition", label: "Pratique", status: "Citée, non indexée", version: "2025" },
  { id: "S16", doc: "Wysocki, Effective Project Management", label: "Pratique", status: "Citée, non indexée", version: "2019" },
  { id: "S17", doc: "Hillson et Simon, Practical Project Risk Management", label: "Pratique", status: "Citée, non indexée", version: "2017" },
  { id: "S18", doc: "Project Management Guide for Startups, PMI", label: "Pratique", status: "Citée, non indexée", version: "2020" },
  { id: "S19", doc: "The Scrum Guide", label: "Pratique", status: "Validée", version: "2020" }
];

// Base d'exemples du MODE DÉMO : ce ne sont PAS des réponses produites par l'agent réel.
export const DEMO_KB = [
  { keys: ["risque", "risk"], label: "ECE", confidence: 0.87,
    answer: "Listez les principaux risques, évaluez-les avec le modèle d'évaluation des risques de la charte, puis indiquez pour chacun une mesure et un responsable [1]. Le modèle d'évaluation des risques de la charte sert à les classer [2].",
    sources: [{ id: "S03", title: "PMF Module 2 : Initiation" }, { id: "S13", title: "Modèles PBP, Project_Charter_Risk_Evaluator" }] },
  { keys: ["réunion", "reunion", "ordre du jour", "compte rendu", "meeting"], label: "ECE", confidence: 0.82,
    answer: "Préparez un ordre du jour avec l'objectif, les points à traiter, leur durée et un responsable. Envoyez-le avant la réunion, puis rédigez un compte rendu avec les décisions et les actions [1]. Le modèle d'ordre du jour de l'école vous fait gagner du temps [2].",
    sources: [{ id: "S12", title: "Good Meetings Practice Document" }, { id: "S13", title: "Modèles PBP, Meeting Agenda" }] },
  { keys: ["planning", "planifier", "wbs", "lots", "échéance", "echeance", "tâche", "tache"], label: "ECE", confidence: 0.8,
    answer: "Découpez le projet en lots (WBS), estimez chaque lot, puis placez-les dans le calendrier en identifiant le chemin critique et une marge de sécurité [1]. Le modèle de Project Plan de l'école donne la structure attendue [2].",
    sources: [{ id: "S05", title: "PMF Module 4 : Resources & costs" }, { id: "S13", title: "Modèles PBP, Project_Plan_Template" }] },
  { keys: ["rapport", "avancement", "statut", "délai", "delai", "budget"], label: "ECE", confidence: 0.78,
    answer: "Un rapport d'avancement résume l'état du projet (délai, budget, risques), les réalisations de la période et les prochaines étapes. Utilisez le modèle de rapport d'état de l'école [1] [2].",
    sources: [{ id: "S07", title: "PMF Module 6 : Execution & Monitoring" }, { id: "S13", title: "Modèles PBP, Status Report" }] },
  { keys: ["scrum", "agile", "sprint"], label: "Pratique", confidence: 0.85,
    answer: "Scrum organise le travail en sprints courts avec trois rôles (Product Owner, Scrum Master, équipe) et des réunions régulières : planification, point quotidien, revue et rétrospective [1].",
    sources: [{ id: "S19", title: "The Scrum Guide" }] }
];
