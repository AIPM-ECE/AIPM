"""Tester un agent sans l'interface.

    python -m aipm.essai finance "Combien coûte une appli la première année ?"
    python -m aipm.essai equipe "Quel statut juridique choisir ?"   (passe par l'orchestrateur)

Le premier mot est le nom du fichier de l'agent (aipm/agents/<nom>.py) ; dans ce
fichier, l'agent porte le même nom que le fichier.
"""

from __future__ import annotations

import importlib
import sys
import time


def afficher(r: dict, duree: float) -> None:
    print(f"\n[{r['agent']} > {r['sous_agent']}]  ({duree:.0f} s)")
    print(r["texte"])
    print("\nSources :", [h.chunk["titre"] for h in r["sources"]] or "aucune")
    if r["alerte"]:
        print("Alerte :", r["alerte"])


def main() -> None:
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    nom, question = sys.argv[1], " ".join(sys.argv[2:])
    debut = time.time()
    if nom == "equipe":
        from .agents.chef_projet import repondre

        reponses = repondre(question)
    else:
        agent = getattr(importlib.import_module(f"aipm.agents.{nom}"), nom)
        reponses = [agent.repondre(question)]
    for r in reponses:
        afficher(r, time.time() - debut)


if __name__ == "__main__":
    main()
