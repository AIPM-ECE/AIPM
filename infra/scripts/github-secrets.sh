#!/usr/bin/env bash
# =============================================================================
# Donne à GitHub Actions l'accès au cluster : écrit les secrets VPS_HOST, SSH_KEY,
# SSH_KNOWN_HOSTS, KUBE_TOKEN et KUBE_CA dans les environnements « staging » et « production ».
# À lancer par un Owner depuis WSL, après site.yml (clé aipm_deploy chargée dans ssh-agent) :
#
#   AIPM_VPS_HOST=<ip> bash infra/scripts/github-secrets.sh
#
# L'accès est d'abord essayé comme le fera GitHub ; rien n'est envoyé s'il échoue. Aucune valeur
# n'est affichée. gh : celui de Linux, sinon celui de Windows (déjà connecté).
# =============================================================================
set -euo pipefail
: "${AIPM_VPS_HOST:?AIPM_VPS_HOST manquant (IP du VPS)}"
DEPOT="${DEPOT:-AIPM-ECE/AIPM}"
CLE="${AIPM_TUNNEL_CLE:-$HOME/.ssh/aipm_tunnel}"
GH="${GH:-$(command -v gh || echo '/mnt/c/Program Files/GitHub CLI/gh.exe')}"
stop() { echo "ARRET : $*" >&2; exit 1; }

umask 077
d=$(mktemp -d); pid=""
trap '[ -z "$pid" ] || kill "$pid" 2>/dev/null || true; rm -rf "$d"' EXIT

"$GH" auth status >/dev/null 2>&1 || stop "gh n'est pas connecté à GitHub."
[ -f "$CLE" ] || stop "clé du tunnel absente : $CLE"
# Empreinte du serveur : celle que l'Owner a déjà vérifiée et acceptée.
ssh-keygen -F "$AIPM_VPS_HOST" | grep ' ssh-ed25519 ' > "$d/known_hosts" || stop "serveur absent de known_hosts."

secret() {
  ssh -n "deploy@$AIPM_VPS_HOST" "sudo k3s kubectl -n aipm-cicd get secret github-deployer-token -o jsonpath='{.data.$1}'" | base64 -d
}
secret token > "$d/token"; secret 'ca\.crt' > "$d/ca.crt"
[ -s "$d/token" ] && [ -s "$d/ca.crt" ] || stop "jeton du cluster introuvable."

echo "1/2 Essai de l'accès, dans les conditions de GitHub"
ssh -i "$CLE" -N -o IdentitiesOnly=yes -o IdentityAgent=none -o BatchMode=yes -o ConnectTimeout=20 \
  -o UserKnownHostsFile="$d/known_hosts" -o StrictHostKeyChecking=yes -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:26443:127.0.0.1:6443 "tunnel@$AIPM_VPS_HOST" </dev/null 2>"$d/ssh.log" &
pid=$!
printf 'header = "Authorization: Bearer %s"\n' "$(cat "$d/token")" > "$d/curl"
code() { curl -s -o /dev/null -w '%{http_code}' --cacert "$d/ca.crt" -K "$d/curl" "https://127.0.0.1:26443$1" || true; }
etat=000
for _ in $(seq 20); do
  kill -0 "$pid" 2>/dev/null || { cat "$d/ssh.log" >&2; stop "tunnel SSH refusé."; }
  etat=$(code /api/v1/namespaces/aipm-staging/pods); [ "$etat" = 000 ] || break
  sleep 1
done
[ "$etat" = 200 ] || stop "le cluster refuse le jeton (code $etat)."
[ "$(code /api/v1/namespaces/aipm-prod/pods)" = 200 ] || stop "aipm-prod inaccessible."
[ "$(code /api/v1/namespaces/vault/secrets)" = 403 ] || stop "le jeton a trop de droits (secrets de « vault » lisibles)."
echo "    staging et prod accessibles, le reste du cluster refusé"

echo "2/2 Envoi des secrets à $DEPOT"
for env in staging production; do
  poser() { "$GH" secret set "$1" --env "$env" --repo "$DEPOT" >/dev/null; }
  printf %s "$AIPM_VPS_HOST" | poser VPS_HOST
  poser SSH_KEY < "$CLE"
  poser SSH_KNOWN_HOSTS < "$d/known_hosts"
  poser KUBE_TOKEN < "$d/token"
  poser KUBE_CA < "$d/ca.crt"
  echo "    $env : $("$GH" secret list --env "$env" --repo "$DEPOT" | cut -f1 | tr '\n' ' ')"
done
echo "TOUT EST BON : GitHub peut déployer sur le serveur."
