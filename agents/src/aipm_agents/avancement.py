"""Rapport d'avancement : indicateurs de valeur acquise calculés par le code, jamais par le modèle.

Formules du cours (PMF Module 6 : Execution & Monitoring) :
SPI = EV / PV, CPI = EV / AC, EAC = AC + (BAC - EV) / CPI,
ETC = (durée de référence - avancement) / SPI.
"""

from pydantic import BaseModel, Field, model_validator

SOURCE = "PMF Module 6 : Execution & Monitoring"
# Autour de 1, l'écart n'est pas significatif : on parle de projet « dans les temps ».
TOLERANCE = 0.05


class Mesures(BaseModel):
    pv: float = Field(ge=0, description="Valeur planifiée (Planned Value)")
    ev: float = Field(ge=0, description="Valeur acquise (Earned Value)")
    ac: float = Field(ge=0, description="Coût réel (Actual Cost)")
    bac: float | None = Field(default=None, gt=0, description="Budget à l'achèvement")
    duree_reference: float | None = Field(default=None, gt=0, description="Durée prévue")
    avancement: float | None = Field(default=None, ge=0, description="Durée déjà écoulée")

    @model_validator(mode="after")
    def coherent(self) -> "Mesures":
        if self.pv == 0 or self.ac == 0:
            raise ValueError("PV et AC doivent être supérieurs à 0 pour calculer SPI et CPI")
        if (self.duree_reference is None) != (self.avancement is None):
            raise ValueError("La durée prévue et la durée écoulée vont ensemble")
        return self


class Indicateurs(BaseModel):
    spi: float
    cpi: float
    sv: float  # écart de délai, EV - PV
    cv: float  # écart de coût, EV - AC
    eac: float | None = None
    vac: float | None = None  # écart à l'achèvement, BAC - EAC
    etc_duree: float | None = None
    delai: str
    cout: str
    lecture: list[str]
    source: str = SOURCE


def _sens(indice: float, bon: str, mauvais: str) -> str:
    if indice >= 1 + TOLERANCE:
        return bon
    if indice <= 1 - TOLERANCE:
        return mauvais
    return "conforme au plan"


def calculer(m: Mesures) -> Indicateurs:
    spi, cpi = m.ev / m.pv, m.ev / m.ac
    delai = _sens(spi, "en avance", "en retard")
    cout = _sens(cpi, "sous le budget", "au-dessus du budget")
    lecture = [
        f"SPI = EV / PV = {m.ev:g} / {m.pv:g} = {spi:.2f} : projet {delai}.",
        f"CPI = EV / AC = {m.ev:g} / {m.ac:g} = {cpi:.2f} : projet {cout}.",
    ]
    eac = vac = etc_duree = None
    if m.bac is not None:
        eac = m.ac + (m.bac - m.ev) / cpi
        vac = m.bac - eac
        lecture.append(
            f"EAC = AC + (BAC - EV) / CPI = {eac:.0f} pour un budget de {m.bac:g} "
            f"(écart à l'achèvement : {vac:+.0f}), si la performance passée se maintient."
        )
    if m.duree_reference is not None and m.avancement is not None:
        etc_duree = (m.duree_reference - m.avancement) / spi
        lecture.append(
            f"Temps restant estimé = (durée prévue - durée écoulée) / SPI = {etc_duree:.1f}, "
            f"contre {m.duree_reference - m.avancement:g} prévu."
        )
    return Indicateurs(
        spi=round(spi, 3),
        cpi=round(cpi, 3),
        sv=round(m.ev - m.pv, 2),
        cv=round(m.ev - m.ac, 2),
        eac=None if eac is None else round(eac, 2),
        vac=None if vac is None else round(vac, 2),
        etc_duree=None if etc_duree is None else round(etc_duree, 2),
        delai=delai,
        cout=cout,
        lecture=lecture,
    )
