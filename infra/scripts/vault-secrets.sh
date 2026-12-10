#!/bin/sh
# =============================================================================
# Saisie initiale (ou rotation) des VALEURS secrètes dans Vault. POSIX sh : se lance dans
# l'image officielle de Vault, depuis Docker Desktop, sans rien installer :
#
#   docker run --rm -it -e VAULT_ADDR=https://vault.<domaine> -e VAULT_TOKEN \
#     -v "${PWD}:/w" hashicorp/vault:2.2.2 sh /w/infra/scripts/vault-secrets.sh
#
# Les mots de passe internes (PostgreSQL, stockage objets) sont GÉNÉRÉS ici et ne
# sont jamais affichés ; les clés externes (DeepSeek, Entra ID, Docker Hub...) sont saisies
# masquées. Rien n'est écrit sur disque.
# =============================================================================
set -eu
: "${VAULT_ADDR:?VAULT_ADDR manquant}"
: "${VAULT_TOKEN:?VAULT_TOKEN manquant (jeton root du bootstrap ou compte owner)}"

alea() { tr -dc 'A-Za-z0-9' </dev/urandom | head -c "${1:-32}"; }
saisir() {  # $1 = libellé ; lecture masquée
  printf '%s : ' "$1" >&2
  stty -echo 2>/dev/null || true; read -r v; stty echo 2>/dev/null || true; printf '\n' >&2
  printf '%s' "$v"
}
saisir_bloc() {  # $1 = libellé ; plusieurs lignes, terminées par une ligne FIN
  echo "$1 : coller le contenu, puis une ligne contenant uniquement FIN" >&2
  b=""; while IFS= read -r l; do [ "$l" = "FIN" ] && break; b="$b$l
"; done
  printf '%s' "$b"
}
existe() { vault kv get -mount=kv "$1" >/dev/null 2>&1; }

for env in staging prod; do
  echo "== Environnement $env"
  existe "aipm/$env/db"     || vault kv put -mount=kv "aipm/$env/db" password="$(alea 40)" >/dev/null
  existe "aipm/$env/objets" || vault kv put -mount=kv "aipm/$env/objets" \
                                 root_user="aipm$(alea 8)" root_password="$(alea 48)" >/dev/null
  if ! existe "aipm/$env/llm"; then
    vault kv put -mount=kv "aipm/$env/llm" api_key="$(saisir "Clé API DeepSeek ($env)")" >/dev/null
  fi
  if ! existe "aipm/$env/entra"; then
    vault kv put -mount=kv "aipm/$env/entra" \
      tenant_id="$(saisir "Entra ID tenant_id ($env, vide si pas encore)")" \
      client_id="$(saisir "Entra ID client_id ($env)")" \
      client_secret="$(saisir "Entra ID client_secret ($env)")" >/dev/null
  fi
done

echo "== Chaîne CI/CD"
existe ci/dockerhub || vault kv put -mount=kv ci/dockerhub \
  username="$(saisir 'Utilisateur Docker Hub')" token="$(saisir 'Jeton PAT Docker Hub (Read, Write, Delete)')" >/dev/null
existe ci/sonar || vault kv put -mount=kv ci/sonar token="$(saisir 'Jeton SonarQube (My Account > Security)')" >/dev/null
existe ci/github || vault kv put -mount=kv ci/github \
  username="$(saisir 'Compte GitHub (lecture)')" token="$(saisir 'PAT GitHub fine-grained, lecture seule')" >/dev/null
if ! existe ci/ssh; then
  cle="$(saisir_bloc 'Clé privée SSH de déploiement')"
  hotes="$(saisir 'Ligne known_hosts du VPS (ssh-keyscan -t ed25519 <ip>, vérifiée)')"
  vault kv put -mount=kv ci/ssh private_key="$cle" known_hosts="$hotes" >/dev/null
fi

if ! existe ci/kubernetes; then
  # Sur le VPS :  k3s kubectl -n aipm-cicd get secret jenkins-deployer-token -o jsonpath='{.data.token}' | base64 -d
  #               k3s kubectl -n aipm-cicd get secret jenkins-deployer-token -o jsonpath='{.data.ca\.crt}' | base64 -d
  jeton="$(saisir 'Jeton du ServiceAccount jenkins-deployer')"
  ac="$(saisir_bloc "Certificat de l'autorité du cluster (PEM)")"
  vault kv put -mount=kv ci/kubernetes token="$jeton" ca_crt="$ac" >/dev/null
fi

echo "Terminé. Contrôle (noms uniquement) :"
vault kv list -mount=kv aipm/prod; vault kv list -mount=kv ci
