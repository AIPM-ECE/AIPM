"""Langue de l'interface : français (langue d'écriture du code) ou anglais.

Le code écrit tous ses textes en français. Quand l'anglais est choisi, chaque texte affiché par
Streamlit (titres, boutons, légendes, aides, colonnes de tableaux, noms de pages…) passe par
`traduire()`, qui cherche sa traduction dans locales/en.json :

- "exact" : texte français -> texte anglais ;
- "modeles" : textes avec des parties variables, écrites {} (ex. "Diagramme de Gantt : {}"),
  pour les textes construits par le code (f-strings). Les parties variables sont gardées.

Un texte sans traduction reste en français : rien ne casse. Pour les retrouver, lancer l'appli
avec AIPM_LANGUE_MANQUES=1 : chaque texte non traduit est ajouté à data/langue_manques.txt.

Ajouter une langue : copier locales/en.json en locales/<code>.json, traduire, ajouter le code
dans LANGUES.
"""

from __future__ import annotations

import functools
import json
import os
import re
import sys
import threading
from pathlib import Path

LANGUES = {"fr": "Français", "en": "English"}
DOSSIER = Path(__file__).resolve().parent.parent / "locales"
MANQUES = Path(__file__).resolve().parent.parent / "data" / "langue_manques.txt"
# Streamlit fait tourner chaque session dans son propre fil. Rangé sur le module threading pour
# survivre au rechargement automatique de ce fichier par Streamlit.
if not hasattr(threading, "_aipm_langue"):
    threading._aipm_langue = threading.local()
_local = threading._aipm_langue


def choisir(code: str) -> None:
    _local.code = code if code in LANGUES else "fr"


def actuelle() -> str:
    return getattr(_local, "code", "fr")


def anglais() -> bool:
    return actuelle() == "en"


def _dictionnaire(code: str) -> tuple[dict, list]:
    fichier = DOSSIER / f"{code}.json"
    if not fichier.exists():
        return {}, []
    return _charger(code, fichier.stat().st_mtime)  # relu dès que le fichier change


@functools.lru_cache(maxsize=4)
def _charger(code: str, _date: float) -> tuple[dict, list]:
    fichier = DOSSIER / f"{code}.json"
    d = json.loads(fichier.read_text(encoding="utf-8"))
    exact = {_cle(k): v for k, v in d.get("exact", {}).items()}
    modeles = []
    # Les modèles les plus précis d'abord : « {} · fait » passe avant « {} · {} ».
    for fr, trad in sorted(
        d.get("modeles", {}).items(), key=lambda m: -len(m[0].replace("{}", ""))
    ):
        motif = re.escape(_cle(fr)).replace(r"\{\}", "(.+?)")
        modeles.append((re.compile(f"^{motif}$", re.DOTALL), trad))
    return exact, modeles


def _cle(texte: str) -> str:
    return re.sub(r"\s+", " ", texte.replace("’", "'")).strip()


def _note_manque(texte: str) -> None:
    if not os.getenv("AIPM_LANGUE_MANQUES") or not re.search(r"[A-Za-zÀ-ÿ]{3}", texte):
        return
    try:
        deja = (
            set(MANQUES.read_text(encoding="utf-8").split("\n§\n")) if MANQUES.exists() else set()
        )
        if texte not in deja:
            with MANQUES.open("a", encoding="utf-8") as f:
                f.write(texte + "\n§\n")
    except OSError:
        pass


_NOEUD = re.compile(r">([^<>]*[A-Za-zÀ-ÿ][^<>]*)<")


def _cherche(texte: str, code: str):
    """Traduction d'un texte sans balise, ou None."""
    exact, modeles = _dictionnaire(code)
    cle = _cle(texte)
    if cle in exact:
        return exact[cle]
    for motif, trad in modeles:
        if m := motif.match(cle):
            # les parties variables peuvent elles-mêmes être des textes connus (« Statut : À faire »)
            return trad.format(*[traduire(g, code) for g in m.groups()])
    return None


_ENVELOPPE = re.compile(r"^(\s*<(\w+)[^<>]*>)(.*)(</\2>\s*)$", re.DOTALL)


def _dans_html(texte: str, code: str) -> str:
    """Traduit un bloc HTML : d'abord tout le contenu de la balise extérieure (« <p>…<b>x</b>…</p> »),
    sinon ses morceaux de texte un à un (cartes, badges, barre de gauche)."""
    if (m := _ENVELOPPE.match(texte)) and "<div" not in m.group(3):
        if (trad := _cherche(m.group(3), code)) is not None:
            return m.group(1) + trad + m.group(4)

    def un(m):
        brut = m.group(1)
        t = brut.strip()
        if t.startswith(("{", "@", "/*")) or "data:" in t:
            return m.group(0)
        trad = _cherche(t, code)
        if trad is None:
            _note_manque(t)
            return m.group(0)
        return ">" + brut.replace(t, trad) + "<"

    return _NOEUD.sub(un, ">" + texte + "<")[1:-1]


def traduire(texte, code: str | None = None):
    """Le texte dans la langue choisie (inchangé en français, ou s'il n'a pas de traduction)."""
    code = code or actuelle()
    if code == "fr" or not isinstance(texte, str) or not texte.strip():
        return texte
    debut = texte.lstrip()[:7].lower()
    if debut.startswith(("<style", "<script", "<svg", "<img")):
        return texte
    if "<" in texte and ">" in texte:  # HTML : texte exact, sinon contenu des balises
        exact, _modeles = _dictionnaire(code)
        return exact.get(_cle(texte)) or _dans_html(texte, code)
    trad = _cherche(texte, code)
    if trad is not None:
        return trad
    if len(texte) < 400:  # les longs textes rédigés par les agents restent tels quels
        # Avertissement fait de plusieurs phrases connues : on les traduit une à une
        phrases = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý0-9⚠(])", texte.strip())
        if len(phrases) > 1:
            traduites = [traduire(ph, code) for ph in phrases]
            if traduites != phrases:
                return " ".join(traduites)
        _note_manque(texte)
    return texte


_ = traduire


# ------------------------------------------------------------------ questions en anglais
# Les fiches, les mots-clés des agents et la mémoire sont en français : une question posée en
# anglais est d'abord ramenée en mots français (data/lexique_en_fr.csv) pour choisir l'agent,
# chercher les extraits et calculer la confiance. Le modèle reçoit la question d'origine et
# répond en anglais.
LEXIQUE = Path(__file__).resolve().parent.parent / "data" / "lexique_en_fr.csv"
_VIDES = {
    "a",
    "an",
    "the",
    "of",
    "to",
    "for",
    "in",
    "on",
    "at",
    "by",
    "with",
    "and",
    "or",
    "is",
    "are",
    "be",
    "am",
    "was",
    "do",
    "does",
    "did",
    "can",
    "could",
    "should",
    "would",
    "will",
    "i",
    "my",
    "me",
    "we",
    "our",
    "us",
    "you",
    "your",
    "it",
    "its",
    "this",
    "that",
    "these",
    "those",
    "there",
    "what",
    "how",
    "which",
    "who",
    "why",
    "where",
    "if",
    "about",
    "from",
    "as",
    "into",
    "have",
    "has",
    "had",
    "need",
    "want",
    "get",
    "any",
    "some",
    "more",
    "most",
    "very",
    "so",
    "just",
    "please",
    "make",
    "let",
    "tell",
    "give",
    "use",
    "using",
    "might",
    "may",
    "must",
    "shall",
    "go",
    "going",
    "know",
    "like",
    "also",
    "then",
    "than",
    "up",
    "out",
    "over",
    "under",
    "all",
    "each",
    "every",
    "other",
    "new",
    "good",
    "best",
    "way",
    "ways",
    "thing",
    "things",
    "really",
}


@functools.lru_cache(maxsize=2)
def _lexique(_date: float) -> list[tuple[re.Pattern, str]]:
    import csv

    with LEXIQUE.open(encoding="utf-8") as f:
        paires = [
            (l["anglais"].strip().lower(), l["francais"].strip())
            for l in csv.DictReader(f)
            if l.get("anglais")
        ]
    paires.sort(key=lambda p: -len(p[0]))  # expressions avant mots seuls
    return [(re.compile(rf"(?<![\w'-]){re.escape(en)}(?![\w'-])"), fr) for en, fr in paires]


def vers_francais(question: str) -> str:
    """Question en anglais -> mots-clés français (inchangée si l'interface est en français)."""
    if not anglais() or not LEXIQUE.exists():
        return question
    texte = question.lower().replace("’", "'")
    reperes = {}
    for i, (motif, fr) in enumerate(_lexique(LEXIQUE.stat().st_mtime)):
        texte = motif.sub(
            lambda m, i=i, fr=fr: reperes.setdefault(f"§{i}§", fr) and f" §{i}§ ", texte
        )
    # Nom propre (GreenBox) : retiré, il ferait chuter la confiance alors que le modèle le reçoit
    # de toute façon avec la question d'origine. Les autres mots inconnus restent : une question
    # hors sujet (« calories in a banana ») doit garder une confiance faible.
    jetons = re.findall(r"[\w'€/-]+", question)
    noms = {
        m.lower()
        for i, m in enumerate(jetons)
        if i > 0 and m[0].isupper() and not m.isupper() and m.lower() not in _VIDES
    }
    mots = [
        reperes.get(m, m)
        for m in re.findall(r"§\d+§|[\w'€/-]+|\?", texte)
        if m in reperes or (m not in _VIDES and m not in noms)
    ]
    return " ".join(mots).replace(" ?", " ?").strip()


CONSIGNE_EN = (
    " IMPORTANT: the user reads English. Write your whole answer in English, even though the "
    "extracts and instructions are in French. Keep the [S1] source markers."
)


def consigne(texte: str) -> str:
    """Consigne envoyée au modèle, adaptée à la langue choisie."""
    if not anglais():
        return texte
    for fr, en in (
        ("Réponds uniquement en français.", "Answer only in English."),
        ("Tu réponds en français", "Tu réponds en anglais"),
        ("en français", "en anglais"),
    ):
        texte = texte.replace(fr, en)
    return texte + CONSIGNE_EN


# ------------------------------------------------------------------ branchement sur Streamlit
# fonction -> (positions des arguments texte, noms des arguments texte)
_TEXTES = {
    "title": ((0,), ("help",)),
    "header": ((0,), ("help",)),
    "subheader": ((0,), ("help",)),
    "markdown": ((0,), ("help",)),
    "caption": ((0,), ("help",)),
    "text": ((0,), ("help",)),
    "info": ((0,), ()),
    "success": ((0,), ()),
    "warning": ((0,), ()),
    "error": ((0,), ()),
    "write": ((0, 1, 2, 3), ()),
    "button": ((0,), ("help",)),
    "download_button": ((0,), ("help",)),
    "form_submit_button": ((0,), ("help",)),
    "link_button": ((0,), ("help",)),
    "popover": ((0,), ("help",)),
    "expander": ((0,), ()),
    "page_link": ((1,), ("label", "help")),
    "metric": ((0,), ("help",)),
    "text_input": ((0,), ("placeholder", "help")),
    "text_area": ((0,), ("placeholder", "help")),
    "number_input": ((0,), ("placeholder", "help")),
    "selectbox": ((0,), ("placeholder", "help")),
    "multiselect": ((0,), ("placeholder", "help")),
    "radio": ((0,), ("help",)),
    "segmented_control": ((0,), ("help",)),
    "pills": ((0,), ("help",)),
    "checkbox": ((0,), ("help",)),
    "toggle": ((0,), ("help",)),
    "slider": ((0,), ("help",)),
    "select_slider": ((0,), ("help",)),
    "date_input": ((0,), ("help",)),
    "file_uploader": ((0,), ("help",)),
    "chat_input": ((0,), ("placeholder",)),
    "spinner": ((0,), ()),
    "status": ((0,), ()),
    "toast": ((0,), ()),
}
_AVEC_CHOIX = {"selectbox", "multiselect", "radio", "segmented_control", "pills", "select_slider"}


def _envelopper(fonction, positions, noms, nom):
    @functools.wraps(fonction)
    def traduite(*args, **kwargs):
        mod = sys.modules.get(__name__)  # le module à jour, même après un rechargement
        traduire = mod.traduire
        if mod.anglais():
            # méthode liée (st.button) ou non liée (DeltaGenerator.button) : décaler les positions
            decalage = (
                1
                if args
                and args[0].__class__.__name__ == "DeltaGenerator"
                and not hasattr(fonction, "__self__")
                else 0
            )
            args = list(args)
            for p in positions:
                i = p + decalage
                if i < len(args) and isinstance(args[i], str):
                    args[i] = traduire(args[i])
            for n in noms:
                if isinstance(kwargs.get(n), str):
                    kwargs[n] = traduire(kwargs[n])
            if nom == "tabs" and args:
                args[decalage] = [traduire(t) for t in args[decalage]]
            if nom in _AVEC_CHOIX:
                choix = kwargs.get("format_func")
                kwargs["format_func"] = (
                    (lambda x, f=choix: traduire(f(x))) if choix else (lambda x: traduire(str(x)))
                )
            if nom == "radio" and isinstance(kwargs.get("captions"), (list, tuple)):
                kwargs["captions"] = [traduire(c) for c in kwargs["captions"]]
        return fonction(*args, **kwargs)

    traduite._aipm_traduite = True
    return traduite


def installer(st) -> None:
    """Branche la traduction sur Streamlit (une seule fois par processus)."""
    from streamlit.delta_generator import DeltaGenerator

    if getattr(DeltaGenerator.button, "_aipm_traduite", False):
        return
    textes = {**_TEXTES, "tabs": ((), ())}
    for nom, (positions, noms) in textes.items():
        if hasattr(DeltaGenerator, nom):
            setattr(
                DeltaGenerator, nom, _envelopper(getattr(DeltaGenerator, nom), positions, noms, nom)
            )
        if hasattr(st, nom) and not getattr(getattr(st, nom), "_aipm_traduite", False):
            if (
                hasattr(DeltaGenerator, nom)
                and getattr(getattr(st, nom), "__self__", None) is not None
            ):
                setattr(
                    st, nom, getattr(getattr(st, nom).__self__, nom)
                )  # lié au nouveau DeltaGenerator
            else:
                setattr(st, nom, _envelopper(getattr(st, nom), positions, noms, nom))
    # Noms des pages
    page = st.Page

    def page_traduite(*args, **kwargs):
        if anglais() and isinstance(kwargs.get("title"), str):
            kwargs["title"] = traduire(kwargs["title"])
        return page(*args, **kwargs)

    page_traduite._aipm_traduite = True
    st.Page = page_traduite
    # Colonnes des tableaux modifiables
    for nom in dir(st.column_config):
        if nom.endswith("Column"):
            setattr(
                st.column_config,
                nom,
                _envelopper(getattr(st.column_config, nom), (0,), ("help",), nom),
            )
