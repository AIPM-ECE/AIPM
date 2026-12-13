"""Routes des tableaux de bord, du traitement des questions par le tuteur et des sources."""

import tempfile
from pathlib import Path as Chemin
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Path, Query, UploadFile
from pydantic import BaseModel

from aipm_backend.auth import Admin, Comptes, Tuteur, utilisateur_optionnel
from aipm_backend.comptes import CompteVu, QuestionVue, SourceVue
from aipm_backend.securite import reglages_auth
from aipm_backend.suivi import (
    QuestionDetail,
    ReponseTuteur,
    SourceDetail,
    Tableau,
    Traitement,
)

# Formats lus par l'ingestion (aipm_ingestion.catalogue.FORMATS) et leur signature :
# on vérifie le contenu, pas seulement l'extension annoncée.
SIGNATURES: dict[str, tuple[bytes, ...]] = {
    ".pdf": (b"%PDF-",),
    ".docx": (b"PK\x03\x04",),
    ".xlsx": (b"PK\x03\x04",),
    ".txt": (),
}
TAILLE_MAX = 20 * 1024 * 1024  # 20 Mo


def formats_pris_en_charge() -> list[str]:
    from aipm_ingestion.catalogue import FORMATS

    return sorted(f for f in FORMATS if f in SIGNATURES)


def fournir_encodeur() -> Any:
    from aipm_backend.main import encodeur  # import tardif : main importe ce module

    return encodeur()


def lecteur(
    compte: Annotated[CompteVu | None, Depends(utilisateur_optionnel)],
) -> CompteVu | None:
    """Les sources et l'aide se lisent connecté, ou sans compte si la connexion est facultative."""
    if compte is None and reglages_auth().auth_obligatoire:
        raise HTTPException(status_code=401, detail="Connexion requise")
    return compte


Lecteur = Annotated[CompteVu | None, Depends(lecteur)]
suivi = APIRouter(tags=["suivi"])


# ---------- Tableaux de bord (temps réel : l'interface les relit toutes les 10 s) ----------


@suivi.get("/tableau-de-bord")
def tableau_de_bord(compte: Tuteur, comptes: Comptes) -> Tableau:
    """Chiffres réels calculés à la demande. L'admin voit en plus comptes et sources."""
    return comptes.tableau(admin=compte.role == "admin")


# ---------- Questions à traiter (tuteur) ----------


@suivi.get("/tuteur/file")
def file_du_tuteur(
    _: Tuteur,
    comptes: Comptes,
    vue: Literal["refus", "avis", "traitees", "toutes"] = "refus",
    limite: Annotated[int, Query(ge=1, le=200)] = 100,
) -> list[QuestionVue]:
    """refus / avis : encore à traiter ; traitees : déjà traitées ; toutes : tout."""
    if vue == "refus":
        return comptes.questions(True, False, limite, a_traiter=True)
    if vue == "avis":
        return comptes.questions(False, True, limite, a_traiter=True)
    if vue == "traitees":
        return comptes.questions(False, False, limite, a_traiter=False)
    return comptes.questions(False, False, limite)


@suivi.get("/tuteur/questions/{message_id}")
def detail_question(
    message_id: Annotated[int, Path(ge=1)], _: Tuteur, comptes: Comptes
) -> QuestionDetail:
    detail = comptes.question(message_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Question inconnue")
    return detail


@suivi.post("/tuteur/questions/{message_id}/traiter")
def traiter_question(
    message_id: Annotated[int, Path(ge=1)], corps: Traitement, _: Tuteur, comptes: Comptes
) -> QuestionDetail:
    """Publier une réponse (visible dans l'aide, anonyme), signaler une source manquante,
    confirmer un refus hors cadre, ou rouvrir (action à null)."""
    note = (corps.note or "").strip() or None
    if corps.action == "repondu" and not note:
        raise HTTPException(status_code=422, detail="Écrivez la réponse à publier")
    detail = comptes.traiter(message_id, corps.action, note)
    if detail is None:
        raise HTTPException(status_code=404, detail="Question inconnue")
    return detail


@suivi.get("/aide/reponses")
def reponses_des_tuteurs(_: Lecteur, comptes: Comptes) -> list[ReponseTuteur]:
    """Réponses publiées par les tuteurs aux questions que l'assistant n'a pas su traiter."""
    return comptes.reponses_tuteurs(50)


# ---------- Sources : lecture pour tous, ajout et retrait par l'admin ----------


class ListeSources(BaseModel):
    formats: list[str]
    sources: list[SourceVue]


@suivi.get("/sources")
def lister_sources(_: Lecteur, comptes: Comptes) -> ListeSources:
    return ListeSources(formats=formats_pris_en_charge(), sources=comptes.sources())


@suivi.get("/sources/{source_id}")
def lire_source(
    source_id: Annotated[int, Path(ge=1)], _: Lecteur, comptes: Comptes
) -> SourceDetail:
    detail = comptes.source(source_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Source inconnue")
    return detail


class SourceAjoutee(BaseModel):
    statut: str
    titre: str


@suivi.post("/admin/sources", status_code=201)
def ajouter_source(
    _: Admin,
    comptes: Comptes,
    encodeur: Annotated[Any, Depends(fournir_encodeur)],
    fichier: Annotated[UploadFile, File()],
    titre: Annotated[str, Form(max_length=300)] = "",
    etiquette: Annotated[Literal["Règle ECE", "Bonne pratique générale"], Form()] = "Règle ECE",
    categorie: Annotated[Literal["cours", "consigne", "modele"], Form()] = "cours",
) -> SourceAjoutee:
    """Indexe un document validé. Seuls les formats lus par l'ingestion sont acceptés."""
    nom = Chemin(fichier.filename or "").name
    extension = Chemin(nom).suffix.lower()
    if extension not in formats_pris_en_charge():
        raise HTTPException(
            status_code=415,
            detail="Format non pris en charge : " + ", ".join(formats_pris_en_charge()),
        )
    contenu = fichier.file.read(TAILLE_MAX + 1)
    if len(contenu) > TAILLE_MAX:
        raise HTTPException(status_code=413, detail="Fichier trop lourd (20 Mo au plus)")
    if not contenu:
        raise HTTPException(status_code=422, detail="Fichier vide")
    signatures = SIGNATURES[extension]
    if signatures and not contenu.startswith(signatures):
        raise HTTPException(status_code=415, detail="Le contenu ne correspond pas à l'extension")
    if extension == ".txt":
        try:
            contenu.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(status_code=415, detail="Texte non UTF-8") from None
    titre = " ".join(titre.split()) or Chemin(nom).stem.replace("_", " ")

    # Fichier temporaire au nom neutre (jamais le nom envoyé), supprimé après lecture
    with tempfile.TemporaryDirectory() as dossier:
        chemin = Chemin(dossier) / f"source{extension}"
        chemin.write_bytes(contenu)
        try:
            statut = comptes.ajouter_source(chemin, titre, etiquette, categorie, encodeur)
        except ValueError as erreur:
            raise HTTPException(status_code=422, detail=str(erreur)) from None
    if statut == "vide":
        raise HTTPException(status_code=422, detail="Aucun texte lisible dans ce document")
    if statut == "doublon":
        raise HTTPException(
            status_code=409, detail="Ce document est déjà indexé sous un autre titre"
        )
    return SourceAjoutee(statut=statut, titre=titre)


@suivi.delete("/admin/sources/{source_id}", status_code=204)
def retirer_source(source_id: Annotated[int, Path(ge=1)], _: Admin, comptes: Comptes) -> None:
    if not comptes.supprimer_source(source_id):
        raise HTTPException(status_code=404, detail="Source inconnue")
