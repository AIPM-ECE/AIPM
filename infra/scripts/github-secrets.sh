#!/usr/bin/env bash
# =============================================================================
# Donne à GitHub Actions l'accès au cluster : écrit les secrets VPS_HOST, SSH_KEY,
# SSH_KNOWN_HOSTS, KUBE_TOKEN et KUBE_CA dans les environnements « staging » et « production »
# (jeton de déploiement) et « supervision » (jeton qui ne peut que lire les alertes).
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

secret() {  # $1 = compte, $2 = champ
  ssh -n "deploy@$AIPM_VPS_HOST" "sudo k3s kubectl -n aipm-cicd get secret $1-token -o jsonpath='{.data.$2}'" | base64 -d
}
secret github-deployer token > "$d/deployer"; secret github-deployer 'ca\.crt' > "$d/ca.crt"
[ -s "$d/deployer" ] && [ -s "$d/ca.crt" ] || stop "jeton du cluster introuvable."
secret github-supervision token > "$d/supervision" || true
[ -s "$d/supervision" ] || stop "compte github-supervision absent : relancer site.yml avec la dernière version du dépôt."

echo "1/2 Essai de l'accès, dans les conditions de GitHub"
ssh -i "$CLE" -N -o IdentitiesOnly=yes -o IdentityAgent=none -o BatchMode=yes -o ConnectTimeout=20 \
  -o UserKnownHostsFile="$d/known_hosts" -o StrictHostKeyChecking=yes -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:26443:127.0.0.1:6443 "tunnel@$AIPM_VPS_HOST" </dev/null 2>"$d/ssh.log" &
pid=$!
entete() { printf 'header = "Authorization: Bearer %s"\n' "$(cat "$d/$1")" > "$d/curl"; }
entete deployer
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
echo "    déploiement : staging et prod accessibles, le reste du cluster refusé"
entete supervision
[ "$(code /api/v1/namespaces/monitoring/services/http:kube-prometheus-stack-alertmanager:9093/proxy/api/v2/alerts)" = 200 ] ||
  stop "les alertes ne sont pas lisibles."
[ "$(code /api/v1/namespaces/aipm-staging/pods)" = 403 ] && [ "$(code /api/v1/namespaces/monitoring/secrets)" = 403 ] ||
  stop "le jeton de supervision a trop de droits."
echo "    supervision : alertes lisibles, tout le reste refusé"

echo "2/2 Envoi des secrets à $DEPOT"
# Environnement « supervision » : utilisable depuis main seulement, sans approbation (lecture seule).
"$GH" api -X PUT "repos/$DEPOT/environments/supervision" \
  -F 'deployment_branch_policy[protected_branches]=false' -F 'deployment_branch_policy[custom_branch_policies]=true' >/dev/null
[ -n "$("$GH" api "repos/$DEPOT/environments/supervision/deployment-branch-policies" --jq '.branch_policies[] | select(.name == "main") | .name')" ] ||
  "$GH" api -X POST "repos/$DEPOT/environments/supervision/deployment-branch-policies" -f name=main >/dev/null
for env in staging production supervision; do
  jeton=deployer; if [ "$env" = supervision ]; then jeton=supervision; fi
  poser() { "$GH" secret set "$1" --env "$env" --repo "$DEPOT" >/dev/null; }
  printf %s "$AIPM_VPS_HOST" | poser VPS_HOST
  poser SSH_KEY < "$CLE"
  poser SSH_KNOWN_HOSTS < "$d/known_hosts"
  poser KUBE_TOKEN < "$d/$jeton"
  poser KUBE_CA < "$d/ca.crt"
  echo "    $env : $("$GH" secret list --env "$env" --repo "$DEPOT" | cut -f1 | tr '\n' ' ')"
done
echo "TOUT EST BON : GitHub peut déployer sur le serveur et lire ses alertes."
