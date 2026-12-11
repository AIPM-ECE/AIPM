#!/bin/sh
# =============================================================================
# Copie les sources de cours (archive .tar.gz, JAMAIS dans Git : droit d'auteur) dans le volume
# aipm-sources d'un environnement. Se lance depuis WSL, avec l'agent SSH chargé (clé deploy) :
#
#   export AIPM_VPS_HOST=<ip>
#   sh infra/scripts/charger-sources.sh staging ~/AIPM_sources_2026-12-11.tar.gz <sha256 attendu>
#
# L'archive commence par « sources/ » (sources/GPM1/…, sources/PBP/…) ; le catalogue
# (ingestion/catalogue.toml) attend GPM1/… à la racine du volume : on retire donc ce niveau.
# Un pod temporaire (même image et mêmes règles « restricted » que le Job d'ingestion) monte le
# volume, reçoit l'archive par le flux SSH, puis est supprimé. Rien n'est écrit sur le disque du VPS
# hors du volume. Les fichiers déjà présents sont remplacés, aucun n'est supprimé.
# Ensuite : Actions → Exploitation → ingestion (branche develop pour staging, main pour prod).
# =============================================================================
set -eu

ENV_CIBLE="${1:-}"
ARCHIVE="${2:-}"
EMPREINTE="${3:-}"
case "$ENV_CIBLE" in staging | prod) ;; *)
  echo "Usage : $0 staging|prod <archive.tar.gz> [sha256]" >&2; exit 2 ;;
esac
[ -f "$ARCHIVE" ] || { echo "Archive introuvable : $ARCHIVE" >&2; exit 2; }
: "${AIPM_VPS_HOST:?définir AIPM_VPS_HOST (adresse du VPS)}"

NS="aipm-$ENV_CIBLE"
POD=aipm-chargement-sources
DISTANT="deploy@$AIPM_VPS_HOST"
# ssh recolle ses arguments en une seule ligne de commande distante : chacun est donc protégé ici.
q() { printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"; }
k() {
  cmd="sudo k3s kubectl -n $NS"
  for a in "$@"; do cmd="$cmd $(q "$a")"; done
  # shellcheck disable=SC2029  # voulu : la commande, déjà protégée, est construite ici
  ssh "$DISTANT" "$cmd"
}

if [ -n "$EMPREINTE" ]; then
  echo "$EMPREINTE  $ARCHIVE" | sha256sum -c - >/dev/null \
    || { echo "Empreinte sha256 différente de celle annoncée : arrêt." >&2; exit 1; }
  echo "✓ empreinte sha256 conforme"
fi
total=$(tar -tzf "$ARCHIVE" | grep -c -v '/$')
echo "Archive : $total fichiers"

IMAGE=$(k get cronjob aipm-ingestion -o 'jsonpath={.spec.jobTemplate.spec.template.spec.containers[0].image}' </dev/null)
[ -n "$IMAGE" ] || { echo "CronJob aipm-ingestion absent de $NS." >&2; exit 1; }
echo "Image utilisée : $IMAGE"

trap 'k delete pod "$POD" --ignore-not-found --wait=false </dev/null >/dev/null 2>&1 || true' EXIT
k delete pod "$POD" --ignore-not-found </dev/null >/dev/null
k apply -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: $POD
  labels: { app.kubernetes.io/name: $POD, app.kubernetes.io/part-of: aipm }
spec:
  restartPolicy: Never
  activeDeadlineSeconds: 900
  automountServiceAccountToken: false
  enableServiceLinks: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    fsGroup: 10001
    fsGroupChangePolicy: OnRootMismatch
    seccompProfile: { type: RuntimeDefault }
  containers:
    - name: chargement
      image: $IMAGE
      imagePullPolicy: IfNotPresent
      command: ["sleep", "900"]
      resources:
        requests: { cpu: 10m, memory: 32Mi }
        limits: { memory: 256Mi }
      securityContext:
        allowPrivilegeEscalation: false
        readOnlyRootFilesystem: true
        capabilities: { drop: ["ALL"] }
      volumeMounts:
        - { name: sources, mountPath: /sources }
  volumes:
    - name: sources
      persistentVolumeClaim: { claimName: aipm-sources }
EOF
k wait --for=condition=Ready "pod/$POD" --timeout=180s </dev/null

echo "Copie en cours…"
k exec -i "$POD" -- tar -xzf - -C /sources --strip-components=1 --no-same-owner <"$ARCHIVE"

present=$(k exec "$POD" -- sh -c 'find /sources -type f | wc -l' </dev/null)
echo "Volume aipm-sources ($NS) : $present fichiers"
k exec "$POD" -- sh -c 'cd /sources && du -sh . && ls' </dev/null
[ "$present" -ge "$total" ] || { echo "Moins de fichiers que dans l'archive : vérifier." >&2; exit 1; }
echo "✓ Sources chargées. Lancer maintenant : Actions → Exploitation → ingestion ($ENV_CIBLE)."
