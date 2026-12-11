# syntax=docker/dockerfile:1.12
# =============================================================================
# Image du front Next.js (contexte de build : frontend/).
#
#   docker buildx build -f docker/frontend.Dockerfile -t aipm-frontend frontend/
#
# Pré-requis côté dev (Varèse) : `output: "standalone"` dans next.config.(js|ts).
# L'API est appelée en relatif (/api) : la MÊME image part en staging puis en prod
# (« build once, deploy many »), seul le domaine change, géré par Traefik.
# =============================================================================

ARG NODE_IMAGE=node:24-alpine

# --- dépendances (couche mise en cache tant que package-lock.json ne bouge pas)
FROM ${NODE_IMAGE} AS deps
WORKDIR /app
RUN --mount=type=bind,source=package.json,target=package.json \
    --mount=type=bind,source=package-lock.json,target=package-lock.json \
    --mount=type=cache,target=/root/.npm \
    npm ci --no-audit --no-fund

# --- build
FROM ${NODE_IMAGE} AS build
# Espace projet interrogé par l'interface (POST /api/projects/{id}/ask). L'API attend un entier :
# la valeur « demo » du mode local donnerait une erreur 422. Le projet n° 1 doit exister dans
# chaque environnement (POST /api/projects la première fois).
ARG NEXT_PUBLIC_PROJECT_ID=1
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1 \
    NEXT_PUBLIC_API_URL=/api \
    NEXT_PUBLIC_PROJECT_ID=${NEXT_PUBLIC_PROJECT_ID}
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build && test -f .next/standalone/server.js \
    || (echo "Ajouter output: 'standalone' dans next.config" && exit 1)

# --- runtime : uniquement la sortie standalone (pas de node_modules complet, pas de sources)
FROM ${NODE_IMAGE} AS runtime
ARG VERSION=dev
ARG REVISION=unknown
LABEL org.opencontainers.image.title="AIPM frontend" \
      org.opencontainers.image.source="https://github.com/AIPM-ECE/AIPM" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.revision="${REVISION}"
RUN apk upgrade --no-cache && rm -rf /usr/local/lib/node_modules/npm /usr/local/bin/npm /usr/local/bin/npx
WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    HOSTNAME=0.0.0.0 \
    PORT=3000
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
COPY --from=build --chown=node:node /app/public ./public
USER 1000:1000
EXPOSE 3000
HEALTHCHECK --interval=15s --timeout=4s --start-period=20s --retries=3 \
  CMD ["node", "-e", "fetch('http://127.0.0.1:3000/').then(r=>process.exit(r.status<500?0:1)).catch(()=>process.exit(1))"]
CMD ["node", "server.js"]
