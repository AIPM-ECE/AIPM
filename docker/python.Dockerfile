# syntax=docker/dockerfile:1.12
# =============================================================================
# Images Python d'AIPM (espace de travail uv) : un seul Dockerfile, une cible par service.
#
#   docker buildx build -f docker/python.Dockerfile --target api       -t aipm-api .
#   docker buildx build -f docker/python.Dockerfile --target ingestion -t aipm-ingestion .
#
# Principes :
#   - multi-stage : uv, compilateurs et caches restent dans « builder », jamais en prod ;
#   - couche des dépendances séparée de celle du code (rebuild en secondes si seul le code change) ;
#   - paquets du workspace installés en wheels (--no-editable) : aucune source copiée en prod ;
#   - utilisateur non-root (uid 10001), aucun secret, aucun ARG sensible, HEALTHCHECK intégré ;
#   - versions des images de base épinglées (à figer par digest via Dependabot).
# =============================================================================

ARG PYTHON_IMAGE=python:3.12-slim-trixie
ARG UV_IMAGE=ghcr.io/astral-sh/uv:0.11

FROM ${UV_IMAGE} AS uv

# -----------------------------------------------------------------------------
# builder : résout et installe les dépendances dans /opt/venv
# -----------------------------------------------------------------------------
FROM ${PYTHON_IMAGE} AS builder
COPY --from=uv /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_FROZEN=1

# Paquet du workspace à installer (aipm-backend, aipm-ingestion...).
ARG PACKAGE
RUN test -n "${PACKAGE}" || (echo "ARG PACKAGE obligatoire" && exit 1)

WORKDIR /src

# 1) Dépendances tierces seules : couche mise en cache tant que uv.lock ne bouge pas.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=agents/pyproject.toml,target=agents/pyproject.toml \
    --mount=type=bind,source=backend/pyproject.toml,target=backend/pyproject.toml \
    --mount=type=bind,source=ingestion/pyproject.toml,target=ingestion/pyproject.toml \
    uv sync --no-dev --no-install-workspace --package "${PACKAGE}"

# 2) Code du workspace, installé en wheels non éditables.
COPY pyproject.toml uv.lock ./
COPY agents ./agents
COPY backend ./backend
COPY ingestion ./ingestion
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --no-dev --no-editable --package "${PACKAGE}"

# -----------------------------------------------------------------------------
# modele : modèle de recherche multilingual-e5-base (licence MIT), version figée par commit et
# vérifiée par empreinte. Intégré à l'image : aucun téléchargement au démarrage d'un pod.
# Changer de modèle impose de réindexer les sources.
# -----------------------------------------------------------------------------
FROM scratch AS modele
ARG MODELE_REVISION=d128750597153bb5987e10b1c3493a34e5a4502a
ADD --chmod=0644 --checksum=sha256:a18a44fad1d0b46ded15928144138cff1135d5cc8233bdd90be5f18822de09a7 \
    https://huggingface.co/intfloat/multilingual-e5-base/resolve/${MODELE_REVISION}/model.safetensors /
ADD --chmod=0644 --checksum=sha256:62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626 \
    https://huggingface.co/intfloat/multilingual-e5-base/resolve/${MODELE_REVISION}/tokenizer.json /
ADD --chmod=0644 --checksum=sha256:cfc8146abe2a0488e9e2a0c56de7952f7c11ab059eca145a0a727afce0db2865 \
    https://huggingface.co/intfloat/multilingual-e5-base/resolve/${MODELE_REVISION}/sentencepiece.bpe.model /
ADD --chmod=0644 \
    https://huggingface.co/intfloat/multilingual-e5-base/resolve/${MODELE_REVISION}/config.json \
    https://huggingface.co/intfloat/multilingual-e5-base/resolve/${MODELE_REVISION}/modules.json \
    https://huggingface.co/intfloat/multilingual-e5-base/resolve/${MODELE_REVISION}/sentence_bert_config.json \
    https://huggingface.co/intfloat/multilingual-e5-base/resolve/${MODELE_REVISION}/special_tokens_map.json \
    https://huggingface.co/intfloat/multilingual-e5-base/resolve/${MODELE_REVISION}/tokenizer_config.json /
# 0755 : --chmod s'applique aussi au dossier créé, qui doit rester traversable.
ADD --chmod=0755 https://huggingface.co/intfloat/multilingual-e5-base/resolve/${MODELE_REVISION}/1_Pooling/config.json /1_Pooling/

# -----------------------------------------------------------------------------
# runtime : base minimale commune, sans uv, sans pip, sans compilateur
# -----------------------------------------------------------------------------
FROM ${PYTHON_IMAGE} AS runtime

ARG VERSION=dev
ARG REVISION=unknown
ARG CREATED=unknown
LABEL org.opencontainers.image.title="AIPM" \
      org.opencontainers.image.description="Assistant IA de gestion de projet de l'ECE" \
      org.opencontainers.image.source="https://github.com/AIPM-ECE/AIPM" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.revision="${REVISION}" \
      org.opencontainers.image.created="${CREATED}" \
      org.opencontainers.image.licenses="NOASSERTION"

# Mises à jour de sécurité de l'OS + suppression de pip (inutile à l'exécution, surface d'attaque).
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/* \
 && (python -m pip uninstall -y pip setuptools wheel >/dev/null 2>&1 || true) \
 && groupadd --system --gid 10001 aipm \
 && useradd --system --uid 10001 --gid aipm --no-create-home --shell /usr/sbin/nologin aipm

COPY --from=modele / /opt/modeles/multilingual-e5-base
COPY --from=builder --chown=root:root /opt/venv /opt/venv
COPY --chmod=0755 docker/entrypoint.sh /usr/local/bin/aipm-entrypoint

# hadolint ignore=DL3064
ENV PATH="/opt/venv/bin:${PATH}" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    AIPM_SECRETS_DIR=/run/secrets/aipm \
    MODELE_EMBEDDING=/opt/modeles/multilingual-e5-base \
    HF_HUB_OFFLINE=1 \
    HF_HOME=/tmp/huggingface \
    AIPM_VERSION=${VERSION}

WORKDIR /app
USER 10001:10001
ENTRYPOINT ["/usr/local/bin/aipm-entrypoint"]

# -----------------------------------------------------------------------------
# Cible « api » : FastAPI servie par uvicorn
# -----------------------------------------------------------------------------
FROM runtime AS api
# Migrations de la base : `python /app/migrer.py`, lancé avant l'API (Compose et Helm).
COPY docker/migrer.py alembic.ini /app/
COPY migrations /app/migrations
EXPOSE 8000
# Le modèle est chargé avant la première requête : démarrage plus long.
HEALTHCHECK --interval=15s --timeout=4s --start-period=180s --start-interval=3s --retries=3 \
  CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).status == 200 else 1)"]
CMD ["uvicorn", "aipm_backend.main:app", \
     "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--forwarded-allow-ips", "*", \
     "--no-server-header", "--timeout-graceful-shutdown", "20"]

# -----------------------------------------------------------------------------
# Cible « ingestion » : tâche ponctuelle (CronJob suspendu sur K3s, profil « jobs » de Compose)
# Lit /sources selon ingestion/catalogue.toml ; une source inchangée est sautée.
# -----------------------------------------------------------------------------
FROM runtime AS ingestion
COPY ingestion/catalogue.toml /app/catalogue.toml
CMD ["python", "-m", "aipm_ingestion.indexer", "--dossier", "/sources", "--catalogue", "/app/catalogue.toml"]
