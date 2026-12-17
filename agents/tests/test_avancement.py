import pytest
from pydantic import ValidationError

from aipm_agents.avancement import Mesures, calculer
from aipm_agents.parcours import ETAPES, etape


def test_indices_du_cours():
    i = calculer(Mesures(pv=100, ev=80, ac=100, bac=500))
    assert (i.spi, i.cpi) == (0.8, 0.8)
    assert i.delai == "en retard" and i.cout == "au-dessus du budget"
    assert i.eac == 100 + (500 - 80) / 0.8  # EAC = AC + (BAC - EV) / CPI
    assert i.vac == 500 - i.eac
    assert i.lecture[0].startswith("SPI = EV / PV = 80 / 100 = 0.80")


def test_proche_de_1_conforme_au_plan():
    i = calculer(Mesures(pv=100, ev=102, ac=98))
    assert i.delai == "conforme au plan" and i.cout == "conforme au plan"
    assert i.eac is None and i.etc_duree is None


def test_temps_restant():
    i = calculer(Mesures(pv=100, ev=120, ac=90, duree_reference=12, avancement=6))
    assert i.delai == "en avance" and i.cout == "sous le budget"
    assert i.etc_duree == 5.0  # (12 - 6) / 1,2


@pytest.mark.parametrize(
    "valeurs",
    [
        {"pv": 0, "ev": 10, "ac": 10},
        {"pv": 10, "ev": 10, "ac": 0},
        {"pv": 10, "ev": 10, "ac": 10, "duree_reference": 12},
        {"pv": -1, "ev": 10, "ac": 10},
    ],
)
def test_mesures_refusees(valeurs):
    with pytest.raises(ValidationError):
        Mesures(**valeurs)


def test_parcours_dans_l_ordre_et_identifiants_uniques():
    assert [e.numero for e in ETAPES] == list(range(len(ETAPES)))
    assert len({e.id for e in ETAPES}) == len(ETAPES)
    assert etape("vision").criteres and etape("inconnue") is None
