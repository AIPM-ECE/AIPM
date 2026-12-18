"""Routes de l'espace « Mon projet » : parcours des étapes PBP et outils de l'équipe."""

from fastapi import APIRouter, HTTPException

from aipm_agents.avancement import Indicateurs, Mesures, calculer
from aipm_agents.parcours import ETAPES, REGLE_DEPOT, Etape, etape
from aipm_backend.routes_suivi import Lecteur

mon_projet = APIRouter(tags=["mon projet"])


@mon_projet.get("/parcours")
def parcours(_: Lecteur) -> dict[str, object]:
    return {"regle_depot": REGLE_DEPOT, "etapes": ETAPES}


@mon_projet.get("/parcours/{etape_id}")
def detail_etape(etape_id: str, _: Lecteur) -> Etape:
    trouvee = etape(etape_id)
    if trouvee is None:
        raise HTTPException(status_code=404, detail="Étape inconnue")
    return trouvee


@mon_projet.post("/outils/avancement")
def rapport_avancement(mesures: Mesures, _: Lecteur) -> Indicateurs:
    """SPI, CPI, EAC calculés par le code ; la lecture en clair est déterministe."""
    return calculer(mesures)
