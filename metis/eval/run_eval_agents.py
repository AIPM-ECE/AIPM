"""Évaluation de la version agents (responsable : Membre 4).

    python -m eval.run_eval_agents            # routage seulement : rapide, Hermes inutile
    python -m eval.run_eval_agents --llm      # fait aussi répondre les agents (temps + note à la main)
    python -m eval.run_eval_agents --agent Comptable   # seulement les questions d'un agent

Les questions sont dans eval/questions_agents.json. Résultats : eval/results/agents_*.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from collections import defaultdict
from pathlib import Path

from aipm.agents.chef_projet import agents_disponibles, aiguiller, repondre

QUESTIONS = Path(__file__).parent / "questions_agents.json"
RESULTATS = Path(__file__).parent / "results"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--llm", action="store_true", help="faire aussi répondre les agents")
    parser.add_argument("--agent", help="ne tester que les questions de cet agent")
    args = parser.parse_args()

    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    if args.agent:
        questions = [q for q in questions if q["agent"] == args.agent]
    par_nom = {a.nom: a for a in agents_disponibles()}
    print("Agents disponibles :", ", ".join(par_nom))

    lignes = []
    bilan = defaultdict(lambda: [0, 0, 0])  # agent -> [questions, bon agent, bon sous-agent]
    for q in questions:
        g = aiguiller(q["question"])  # parcours complet de l'appli : accueil puis mots-clés
        agents = g.agents
        obtenus = [a.nom for a in agents] or ["Hors sujet"]
        attendus = [q["agent"]] + ([q["agent_2"]] if q.get("agent_2") else [])
        bon_agent = all(a in obtenus for a in attendus)
        if agents:
            cible = par_nom[q["agent"]] if q["agent"] in obtenus else agents[0]
            sous = (
                g.sous_agent
                if g.sous_agent and cible is agents[0]
                else cible.choisir_sous_agent(g.question or q["question"]).nom
            )
        else:
            sous = "Hors sujet"
        bon_sous = sous == q.get("sous_agent")
        ligne = {
            "id": q["id"],
            "question": q["question"],
            "agent_attendu": " + ".join(attendus),
            "agent_obtenu": " + ".join(obtenus),
            "bon_agent": bon_agent,
            "sous_agent_attendu": q.get("sous_agent", ""),
            "sous_agent_obtenu": sous,
            "bon_sous_agent": bon_sous,
        }
        if args.llm:
            debut = time.time()
            rs = repondre(q["question"])  # toute l'équipe, comme dans l'interface
            ligne.update(
                {
                    "secondes": round(time.time() - debut),
                    "alerte_attendue": q.get("alerte"),
                    "alerte_obtenue": any(r["alerte"] for r in rs),
                    "reponse": "\n\n".join(f"[{r['agent']}] {r['texte']}" for r in rs),
                    "note_humaine": "",
                }
            )
            print(f"  {q['id']} : {ligne['secondes']} s")
        lignes.append(ligne)
        b = bilan[q["agent"]]
        b[0] += 1
        b[1] += bon_agent
        b[2] += bon_sous
        if not bon_agent:
            print(
                f"  RATÉ {q['id']} « {q['question']} » -> {ligne['agent_obtenu']} (attendu {ligne['agent_attendu']})"
            )

    print("\nAgent                 bon agent   bon sous-agent")
    for nom, (n, a, s) in sorted(bilan.items()):
        print(f"{nom:<22}{a:>4}/{n:<6}{s:>6}/{n}")
    total = len(lignes)
    if total:
        print(
            f"{'TOTAL':<22}{sum(l['bon_agent'] for l in lignes):>4}/{total:<6}"
            f"{sum(l['bon_sous_agent'] for l in lignes):>6}/{total}"
        )
        RESULTATS.mkdir(exist_ok=True)
        fichier = RESULTATS / time.strftime("agents_%Y%m%d_%H%M.csv")
        with fichier.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(lignes[0].keys()))
            w.writeheader()
            w.writerows(lignes)
        print(f"\nRésultats détaillés : {fichier}")


if __name__ == "__main__":
    main()
