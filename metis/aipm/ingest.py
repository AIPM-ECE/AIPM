"""Ingestion : registre des sources approuvées -> lecture des fichiers -> découpage en extraits.

Usage :
    python -m aipm.ingest            # met à jour le registre puis reconstruit l'index
    python -m aipm.ingest --scan     # met seulement à jour le registre

Le registre (data/registre_sources.csv) est la liste des documents autorisés.
Seules les lignes avec approuve=oui sont indexées. Un nouveau fichier ajouté
dans data/raw/ apparaît dans le registre avec approuve=a_verifier : il faut
le passer à "oui" après validation (règle « seules les sources approuvées »).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import config

SUPPORTED = {".pdf", ".docx", ".xls", ".md", ".txt", ".htm", ".html"}
REGISTRY_FIELDS = ["fichier", "type", "titre", "approuve", "notes"]


@dataclass
class Chunk:
    id: str
    source: str  # chemin relatif dans data/raw
    titre: str
    type: str  # "ecole" ou "general"
    texte: str
    # Pages officielles citées dans l'extrait : [{"titre": ..., "url": ...}]. Le lien est retiré
    # du texte (moins de mots pour le modèle) et gardé ici pour l'afficher à l'utilisateur.
    liens: list = field(default_factory=list)


# ---------------------------------------------------------------- registre


def read_registry() -> list[dict]:
    if not config.REGISTRY_FILE.exists():
        return []
    with config.REGISTRY_FILE.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_registry(rows: list[dict]) -> None:
    with config.REGISTRY_FILE.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=REGISTRY_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def scan_sources(default_approval: str = "a_verifier") -> list[dict]:
    """Ajoute au registre les fichiers de data/raw qui n'y sont pas encore."""
    rows = read_registry()
    known = {r["fichier"] for r in rows}
    for path in sorted(config.RAW_DIR.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED:
            continue
        rel = path.relative_to(config.RAW_DIR).as_posix()
        if rel in known:
            continue
        top = rel.split("/", 1)[0]
        rows.append(
            {
                "fichier": rel,
                # ecole / general : prototype v0.1 ; tout autre dossier = documents d'un agent
                "type": top if top in ("ecole", "general") else "agent",
                "titre": path.stem.replace("_", " "),
                "approuve": default_approval,
                "notes": "",
            }
        )
    write_registry(rows)
    return rows


# ---------------------------------------------------------------- lecture


def read_pdf(path: Path) -> str:
    from pypdf import PdfReader

    return "\n\n".join((page.extract_text() or "") for page in PdfReader(path).pages)


def read_docx(path: Path) -> str:
    import docx

    document = docx.Document(path)
    parts = [p.text for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = []
            for cell in row.cells:
                text = cell.text.strip()
                if text and text not in cells:  # cellules fusionnées répétées
                    cells.append(text)
            if cells:
                parts.append(" | ".join(cells))
    return "\n\n".join(parts)


def read_xls(path: Path) -> str:
    import xlrd

    book = xlrd.open_workbook(path)
    parts = []
    for sheet in book.sheets():
        lines = []
        for r in range(sheet.nrows):
            values = [str(v).strip() for v in sheet.row_values(r) if str(v).strip()]
            if values:
                lines.append(" | ".join(values))
        if lines:
            parts.append(f"Feuille : {sheet.name}\n" + "\n".join(lines))
    return "\n\n".join(parts)


def read_html(path: Path) -> str:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    text = re.sub(r"(?s)<[^>]+>", "\n", raw)
    return re.sub(r"\n\s*\n+", "\n\n", text)


def read_file(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".pdf":
        return read_pdf(path)
    if ext == ".docx":
        return read_docx(path)
    if ext == ".xls":
        return read_xls(path)
    if ext in {".htm", ".html"}:
        return read_html(path)
    return path.read_text(encoding="utf-8", errors="ignore")


# ---------------------------------------------------------------- découpage


def clean(text: str) -> str:
    text = text.replace("\x0b", "\n").replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()


def split_text(text: str, size: int, overlap: int) -> list[str]:
    """Regroupe les paragraphes en extraits d'environ `size` caractères.

    Les titres Markdown (## ...) démarrent toujours un nouvel extrait, pour que
    chaque section garde son sens.
    """
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        starts_section = para.startswith("#")
        if current and (starts_section or len(current) + len(para) + 2 > size):
            chunks.append(current)
            tail = current[-overlap:] if overlap and not starts_section else ""
            current = (tail + "\n\n" if tail else "") + para
        else:
            current = f"{current}\n\n{para}" if current else para
        while len(current) > size * 1.5:  # paragraphe énorme : coupe dure
            chunks.append(current[:size])
            current = current[size - overlap :]
    if current:
        chunks.append(current)
    return [c for c in chunks if len(c.strip()) > 40]


# ---------------------------------------------------------------- liens des sources
LIEN_MD = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")


def extraire_liens(texte: str) -> tuple[str, list[dict]]:
    """« [Titre](https://…) » -> « Titre » dans le texte, et le lien gardé à part (sans doublon)."""
    liens = []
    for titre, url in LIEN_MD.findall(texte):
        if url not in [l["url"] for l in liens]:
            liens.append({"titre": titre.strip(), "url": url})
    return LIEN_MD.sub(r"\1", texte), liens


# ---------------------------------------------------------------- index


def build_index() -> list[Chunk]:
    rows = scan_sources()
    approved = [r for r in rows if r["approuve"].strip().lower() == "oui"]
    chunks: list[Chunk] = []
    for row in approved:
        path = config.RAW_DIR / row["fichier"]
        if not path.exists():
            print(f"  ! introuvable : {row['fichier']}")
            continue
        try:
            text = clean(read_file(path))
        except Exception as exc:  # un fichier illisible ne doit pas bloquer l'index
            print(f"  ! erreur de lecture {row['fichier']} : {exc}")
            continue
        # Seule une fiche entièrement tirée de pages officielles (notes du registre) prête ses liens
        # à ses parties sans lien ; une fiche mixte (équipe + pages officielles) ne le fait pas.
        officielle = row.get("notes", "").startswith("Pages officielles")
        liens_fiche = extraire_liens(text)[1] if officielle else []
        for i, piece in enumerate(split_text(text, config.CHUNK_SIZE, config.CHUNK_OVERLAP)):
            texte, liens = extraire_liens(piece)
            # Partie sans lien (introduction, conseils) d'une fiche écrite à partir de pages
            # officielles : elle renvoie aux pages de sa fiche.
            liens = liens or liens_fiche[:2]
            chunks.append(
                Chunk(
                    id=f"{row['fichier']}#{i}",
                    source=row["fichier"],
                    titre=row["titre"],
                    type=row["type"],
                    texte=texte,
                    liens=liens,
                )
            )
    config.INDEX_DIR.mkdir(parents=True, exist_ok=True)
    config.CHUNKS_FILE.write_text(
        json.dumps([asdict(c) for c in chunks], ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    pending = sum(1 for r in rows if r["approuve"].strip().lower() != "oui")
    print(
        f"{len(approved)} sources approuvées, {len(chunks)} extraits indexés "
        f"({pending} source(s) en attente de validation dans le registre)."
    )
    return chunks


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--scan", action="store_true", help="met seulement à jour le registre")
    args = parser.parse_args()
    if args.scan:
        rows = scan_sources()
        print(f"Registre : {len(rows)} fichiers ({config.REGISTRY_FILE})")
    else:
        build_index()


if __name__ == "__main__":
    main()
