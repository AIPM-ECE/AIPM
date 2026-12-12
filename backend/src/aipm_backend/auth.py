"""Connexion par jeton JWT, back office (admin) et espace tuteur.

Rôles (affichés dans l'interface) :
- membre          : Membre d'équipe
- chef_de_projet  : Chef de projet
- tuteur          : Tuteur / sponsor (professeur)
- admin           : Admin pédagogique (back office)
"""

from typing import Annotated, Any

import jwt
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from aipm_agents.schemas import Role
from aipm_backend.comptes import (
    CompteVu,
    DepotComptes,
    DepotComptesSQL,
    Plateforme,
    QuestionVue,
    SourceVue,
    Statistiques,
)
from aipm_backend.securite import (
    EMPREINTE_FACTICE,
    Limiteur,
    creer_jeton,
    hacher,
    limiteur_comptes,
    limiteur_ip,
    lire_jeton,
    reglages_auth,
    verifier,
    verifier_jeton_entra,
)

CompteId = Annotated[int, Path(ge=1, le=2_147_483_647)]
EMAIL = r"^[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+$"
NOM = r"^[^<>\x00-\x1f]+$"


def depot_comptes() -> DepotComptes:
    from aipm_backend.main import moteur  # import tardif : main importe ce module

    return DepotComptesSQL(moteur())


Comptes = Annotated[DepotComptes, Depends(depot_comptes)]
_porteur = HTTPBearer(auto_error=False)

NON_CONNECTE = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Connexion requise ou expirée",
    headers={"WWW-Authenticate": "Bearer"},
)


def utilisateur_optionnel(
    comptes: Comptes,
    jeton: Annotated[HTTPAuthorizationCredentials | None, Depends(_porteur)],
) -> CompteVu | None:
    """None sans jeton ; 401 si le jeton est faux, expiré ou si le compte est désactivé."""
    if jeton is None:
        return None
    try:
        charge = lire_jeton(jeton.credentials)
        compte = comptes.par_id(int(charge["sub"]))
    except (jwt.InvalidTokenError, ValueError):
        raise NON_CONNECTE from None
    if compte is None or not compte.actif:
        raise NON_CONNECTE
    return compte.vu()


def utilisateur_courant(
    compte: Annotated[CompteVu | None, Depends(utilisateur_optionnel)],
) -> CompteVu:
    if compte is None:
        raise NON_CONNECTE
    return compte


def exiger(*roles: Role):
    def verifier_role(compte: Annotated[CompteVu, Depends(utilisateur_courant)]) -> CompteVu:
        if compte.role not in roles:
            raise HTTPException(status_code=403, detail="Accès réservé")
        return compte

    return verifier_role


Connecte = Annotated[CompteVu, Depends(utilisateur_courant)]
Admin = Annotated[CompteVu, Depends(exiger("admin"))]
Tuteur = Annotated[CompteVu, Depends(exiger("tuteur", "admin"))]


# ---------- Connexion ----------


class Identifiants(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    mot_de_passe: str = Field(min_length=1, max_length=200)


class Jeton(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expire_dans: int
    utilisateur: CompteVu


class ChangementMotDePasse(BaseModel):
    ancien: str = Field(min_length=1, max_length=200)
    nouveau: str = Field(min_length=10, max_length=200)


connexion = APIRouter(prefix="/auth", tags=["connexion"])


def _jeton_pour(compte, comptes: DepotComptes) -> Jeton:
    comptes.noter_connexion(compte.id)
    jeton, duree = creer_jeton(compte.id, compte.role)
    return Jeton(access_token=jeton, expire_dans=duree, utilisateur=compte.vu())


@connexion.post("/login")
def se_connecter(
    corps: Identifiants,
    requete: Request,
    comptes: Comptes,
    par_compte: Annotated[Limiteur, Depends(limiteur_comptes)],
    par_ip: Annotated[Limiteur, Depends(limiteur_ip)],
) -> Jeton:
    email = corps.email.strip().lower()
    ip = requete.client.host if requete.client else "inconnue"
    attente = max(par_compte.attente(email), par_ip.attente(ip))
    if attente:
        raise HTTPException(
            status_code=429,
            detail=f"Trop d'essais : réessayez dans {attente // 60 + 1} minute(s)",
            headers={"Retry-After": str(attente)},
        )
    compte = comptes.par_email(email)
    # Même message et même durée que le compte existe ou non
    bon = verifier(corps.mot_de_passe, compte.mot_de_passe if compte else EMPREINTE_FACTICE)
    if compte is None or not bon or not compte.actif:
        par_compte.echec(email)
        par_ip.echec(ip)
        raise HTTPException(status_code=401, detail="E-mail ou mot de passe incorrect")
    par_compte.effacer(email)
    return _jeton_pour(compte, comptes)


class ConfigEntra(BaseModel):
    actif: bool
    tenant_id: str = ""
    client_id: str = ""


class JetonEntra(BaseModel):
    id_token: str = Field(min_length=20, max_length=20_000)
    nonce: str = Field(min_length=16, max_length=200)


@connexion.get("/entra/config")
def config_entra() -> ConfigEntra:
    """Ce dont l'interface a besoin pour envoyer vers Microsoft (rien de secret)."""
    r = reglages_auth()
    if not r.entra_actif():
        return ConfigEntra(actif=False)
    return ConfigEntra(
        actif=True, tenant_id=r.entra_tenant_id.strip(), client_id=r.entra_client_id.strip()
    )


@connexion.post("/entra")
def se_connecter_entra(corps: JetonEntra, comptes: Comptes) -> Jeton:
    """Échange un id_token Microsoft contre un jeton AIPM. Le compte doit avoir été créé par
    l'admin pédagogique (même e-mail) : la connexion ECE ne crée pas d'accès toute seule."""
    if not reglages_auth().entra_actif():
        raise HTTPException(status_code=404, detail="Connexion ECE non configurée")
    try:
        charge = verifier_jeton_entra(corps.id_token, corps.nonce)
    except jwt.PyJWKClientError:
        raise HTTPException(status_code=503, detail="Microsoft injoignable, réessayez") from None
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Connexion Microsoft invalide") from None
    email = str(charge.get("email") or charge.get("preferred_username") or "").strip().lower()
    compte = comptes.par_email(email) if email else None
    if compte is None or not compte.actif:
        raise HTTPException(
            status_code=403,
            detail="Aucun accès AIPM pour ce compte : demandez-le à l'admin pédagogique",
        )
    return _jeton_pour(compte, comptes)


def amorcer_admin(comptes: DepotComptes) -> bool:
    """Crée le premier admin depuis ADMIN_EMAIL / ADMIN_MOT_DE_PASSE s'il n'y a encore aucun
    admin actif. Ne touche à rien sinon. Renvoie True si un compte a été créé."""
    r = reglages_auth()
    if not r.admin_email or len(r.admin_mot_de_passe) < 10 or comptes.admins_actifs() > 0:
        return False
    if comptes.par_email(r.admin_email):
        return False
    comptes.creer(r.admin_nom, r.admin_email, "admin", hacher(r.admin_mot_de_passe))
    return True


@connexion.get("/me")
def moi(compte: Connecte) -> CompteVu:
    return compte


@connexion.post("/mot-de-passe", status_code=204)
def changer_mot_de_passe(corps: ChangementMotDePasse, compte: Connecte, comptes: Comptes) -> None:
    complet = comptes.par_id(compte.id)
    if complet is None or not verifier(corps.ancien, complet.mot_de_passe):
        raise HTTPException(status_code=400, detail="Mot de passe actuel incorrect")
    comptes.modifier(compte.id, {"mot_de_passe": hacher(corps.nouveau)})


# ---------- Back office (admin pédagogique) ----------


class NouveauCompte(BaseModel):
    nom: str = Field(min_length=1, max_length=120, pattern=NOM)
    email: str = Field(max_length=255, pattern=EMAIL)
    role: Role = "membre"
    # Mot de passe provisoire, transmis à la personne hors de l'application
    mot_de_passe: str = Field(min_length=10, max_length=200)


class ModificationCompte(BaseModel):
    nom: str | None = Field(default=None, min_length=1, max_length=120, pattern=NOM)
    role: Role | None = None
    actif: bool | None = None
    mot_de_passe: str | None = Field(default=None, min_length=10, max_length=200)


class ReglagesPlateforme(BaseModel):
    seuil_confiance: float | None = Field(default=None, ge=0.3, le=0.99)
    message_accueil: str = Field(default="", max_length=500, pattern=r"^[^<>\x00]*$")
    maintenance: bool = False


admin = APIRouter(prefix="/admin", tags=["back office"])


@admin.get("/utilisateurs")
def lister_comptes(_: Admin, comptes: Comptes) -> list[CompteVu]:
    return comptes.lister()


@admin.post("/utilisateurs", status_code=201)
def creer_compte(corps: NouveauCompte, _: Admin, comptes: Comptes) -> CompteVu:
    if comptes.par_email(corps.email):
        raise HTTPException(status_code=409, detail="Un compte existe déjà avec cet e-mail")
    return comptes.creer(corps.nom.strip(), corps.email, corps.role, hacher(corps.mot_de_passe))


@admin.patch("/utilisateurs/{compte_id}")
def modifier_compte(
    compte_id: CompteId, corps: ModificationCompte, moi: Admin, comptes: Comptes
) -> CompteVu:
    cible = comptes.par_id(compte_id)
    if cible is None:
        raise HTTPException(status_code=404, detail="Compte inconnu")
    champs: dict[str, Any] = corps.model_dump(exclude_none=True)
    retire_admin = (
        cible.role == "admin"
        and cible.actif
        and (champs.get("role", "admin") != "admin" or champs.get("actif") is False)
    )
    if retire_admin and compte_id == moi.id:
        raise HTTPException(
            status_code=409, detail="Vous ne pouvez pas retirer vos propres droits d'admin"
        )
    if retire_admin and comptes.admins_actifs() <= 1:
        raise HTTPException(status_code=409, detail="Il doit rester au moins un admin actif")
    if "mot_de_passe" in champs:
        champs["mot_de_passe"] = hacher(champs["mot_de_passe"])
    if "nom" in champs:
        champs["nom"] = champs["nom"].strip()
    return comptes.modifier(compte_id, champs)


@admin.get("/statistiques")
def statistiques(_: Admin, comptes: Comptes) -> Statistiques:
    return comptes.statistiques()


@admin.get("/plateforme")
def lire_plateforme(_: Admin, comptes: Comptes) -> Plateforme:
    return comptes.plateforme()


@admin.put("/plateforme")
def enregistrer_plateforme(corps: ReglagesPlateforme, _: Admin, comptes: Comptes) -> Plateforme:
    return comptes.enregistrer_plateforme(Plateforme(**corps.model_dump()))


@admin.get("/sources")
def lister_sources(_: Admin, comptes: Comptes) -> list[SourceVue]:
    return comptes.sources()


# ---------- Espace tuteur / sponsor (professeurs) ----------

tuteur = APIRouter(prefix="/tuteur", tags=["espace tuteur"])


@tuteur.get("/questions")
def questions_des_equipes(
    _: Tuteur,
    comptes: Comptes,
    refus: bool = False,
    avis_negatif: bool = False,
    limite: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[QuestionVue]:
    """Questions anonymes des équipes : toutes, seulement les refus, ou celles mal notées."""
    return comptes.questions(refus, avis_negatif, limite)


# ---------- Informations publiques ----------

public = APIRouter(tags=["plateforme"])


class Annonce(BaseModel):
    message_accueil: str
    maintenance: bool


@public.get("/plateforme")
def annonce(comptes: Comptes) -> Annonce:
    """Message d'accueil et maintenance, affichés par l'interface avant la connexion."""
    p = comptes.plateforme()
    return Annonce(message_accueil=p.message_accueil, maintenance=p.maintenance)
