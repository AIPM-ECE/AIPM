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

COPY --from=builder --chown=root:root /opt/venv /opt/venv
COPY --chmod=0755 docker/entrypoint.sh /usr/local/bin/aipm-entrypoint

# hadolint ignore=DL3064
ENV PATH="/opt/venv/bin:${PATH}" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    AIPM_SECRETS_DIR=/run/secrets/aipm \
    AIPM_VERSION=${VERSION}

WORKDIR /app
USER 10001:10001
ENTRYPOINT ["/usr/local/bin/aipm-entrypoint"]

# -----------------------------------------------------------------------------
# Cible « api » : FastAPI servie par uvicorn
# -----------------------------------------------------------------------------
FROM runtime AS api
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=4s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).status == 200 else 1)"]
CMD ["uvicorn", "aipm_backend.main:app", \
     "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--forwarded-allow-ips", "*", \
     "--no-server-header", "--timeout-graceful-shutdown", "20"]

# -----------------------------------------------------------------------------
# Cible « ingestion » : tâche ponctuelle (CronJob suspendu sur K3s, profil « jobs » de Compose)
# Contrat avec l'équipe dev : le paquet doit exposer `python -m aipm_ingestion`.
# -----------------------------------------------------------------------------
FROM runtime AS ingestion
CMD ["python", "-m", "aipm_ingestion"]
