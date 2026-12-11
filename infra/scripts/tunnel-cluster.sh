#!/bin/sh
# =============================================================================
# Accès au cluster K3s depuis un runner GitHub Actions (machine jetable).
#
# L'API Kubernetes n'est PAS exposée sur Internet : on ouvre un tunnel SSH avec le compte
# « tunnel » du VPS (sans shell, limité à 127.0.0.1:6443), puis on s'authentifie avec le jeton
# du ServiceAccount « github-deployer », limité aux namespaces aipm-staging et aipm-prod.
#
# Entrées (secrets de l'environnement GitHub) : VPS_HOST, SSH_KEY, SSH_KNOWN_HOSTS, KUBE_TOKEN,
# KUBE_CA. Sortie : KUBECONFIG, transmis aux étapes suivantes par GITHUB_ENV.
# =============================================================================
set -eu
for v in VPS_HOST SSH_KEY SSH_KNOWN_HOSTS KUBE_TOKEN KUBE_CA; do
  eval "val=\${$v:-}"
  [ -n "$val" ] || { echo "::error::Secret $v absent de cet environnement GitHub (docs/EXPLOITATION.md, étape 3.5)"; exit 1; }
done

umask 077
d="${RUNNER_TEMP:-/tmp}/k8s"; mkdir -p "$d"
printf '%s\n' "$SSH_KEY" | tr -d '\r' > "$d/cle"
printf '%s\n' "$SSH_KNOWN_HOSTS" | tr -d '\r' > "$d/known_hosts"
printf '%s\n' "$KUBE_CA" | tr -d '\r' > "$d/ca.crt"

# Sorties redirigées : sinon le processus en arrière-plan retiendrait la fin de l'étape.
# Trois tentatives : le 11/12, une coupure réseau passagère entre un runner et le VPS a fait
# échouer un déploiement (délai de connexion dépassé, rien reçu par sshd).
ouvrir_tunnel() {
  ssh -i "$d/cle" -p "${VPS_SSH_PORT:-22}" -E "$d/ssh.log" -fN \
    -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=20 \
    -o UserKnownHostsFile="$d/known_hosts" -o StrictHostKeyChecking=yes \
    -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
    -L 127.0.0.1:16443:127.0.0.1:6443 "tunnel@$VPS_HOST" </dev/null >/dev/null 2>&1
}
essai=1
until ouvrir_tunnel; do
  if [ "$essai" -ge 3 ]; then
    echo "::error::Tunnel SSH impossible après $essai tentatives"; cat "$d/ssh.log"; exit 1
  fi
  echo "::warning::Tunnel SSH : tentative $essai échouée, nouvel essai dans $((essai * 15)) s"
  sleep $((essai * 15))
  essai=$((essai + 1))
done

export KUBECONFIG="$d/kubeconfig"
kubectl config set-cluster aipm --server=https://127.0.0.1:16443 \
  --certificate-authority="$d/ca.crt" --embed-certs=true >/dev/null
kubectl config set-credentials github-deployer --token="$KUBE_TOKEN" >/dev/null
kubectl config set-context aipm --cluster=aipm --user=github-deployer >/dev/null
kubectl config use-context aipm >/dev/null
kubectl get nodes
if [ -n "${GITHUB_ENV:-}" ]; then echo "KUBECONFIG=$KUBECONFIG" >> "$GITHUB_ENV"; fi
