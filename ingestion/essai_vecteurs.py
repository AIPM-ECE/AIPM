"""Essai à la main du vrai modèle : uv run python ingestion/essai_vecteurs.py"""

from aipm_agents.vecteurs import EncodeurE5, similarite

encodeur = EncodeurE5()
question = encodeur.encoder_question("Comment identifier les risques d'un projet ?")
passages = [
    "Risk identification: list the threats and opportunities that may affect the project.",
    "Stakeholder management tool: categorise stakeholders and prioritise their needs.",
    "Project Charter table: project name, sponsor, start date.",
]
for texte, vecteur in zip(passages, encodeur.encoder_passages(passages), strict=True):
    print(f"{similarite(question, vecteur):.3f}  {texte}")
