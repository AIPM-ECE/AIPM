#!/bin/sh
# =============================================================================
# Saisie initiale (ou rotation) des VALEURS secrètes de l'application dans Vault. POSIX sh : se
# lance DANS le pod Vault, qui n'est pas exposé sur Internet (poste avec kubectl) :
#
#   kubectl -n vault exec -i vault-0 -- sh -c 'cat > /tmp/s.sh' < infra/scripts/vault-secrets.sh
#   kubectl -n vault exec -it vault-0 -- sh /tmp/s.sh
#
# Les mots de passe internes (PostgreSQL, stockage objets) sont GÉNÉRÉS ici et ne
# sont jamais affichés, comme la clé JWT ; les clés externes (DeepSeek, Entra ID) et le
# premier admin sont saisis sans écho. Rien n'est écrit sur disque.
# =============================================================================
set -eu
export VAULT_ADDR="${VAULT_ADDR:-http://127.0.0.1:8200}"

alea() { tr -dc 'A-Za-z0-9' </dev/urandom | head -c "${1:-32}"; }
saisir() {  # $1 = libellé ; lecture masquée
  printf '%s : ' "$1" >&2
  stty -echo 2>/dev/null || true; read -r v; stty echo 2>/dev/null || true; printf '\n' >&2
  printf '%s' "$v"
}
[ -n "${VAULT_TOKEN:-}" ] || VAULT_TOKEN="$(saisir 'Jeton Vault (root au premier lancement, sinon celui d un Owner)')"
export VAULT_TOKEN
existe() { vault kv get -mount=kv "$1" >/dev/null 2>&1; }

for env in staging prod; do
  echo "== Environnement $env"
  existe "aipm/$env/db"     || vault kv put -mount=kv "aipm/$env/db" password="$(alea 40)" >/dev/null
  existe "aipm/$env/objets" || vault kv put -mount=kv "aipm/$env/objets" \
                                 root_user="aipm$(alea 8)" root_password="$(alea 48)" >/dev/null
  # Clé de signature des jetons de connexion (JWT) : générée, jamais affichée
  existe "aipm/$env/jwt"    || vault kv put -mount=kv "aipm/$env/jwt" secret="$(alea 64)" >/dev/null
  # Premier admin pédagogique, créé par l'API au démarrage s'il n'existe aucun admin
  if ! existe "aipm/$env/admin"; then
    vault kv put -mount=kv "aipm/$env/admin" \
      email="$(saisir "E-mail du premier admin pédagogique ($env, vide pour plus tard)")" \
      password="$(saisir "Son mot de passe (10 caractères minimum)")" >/dev/null
  fi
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

echo "Terminé. Contrôle (noms uniquement) :"
vault kv list -mount=kv aipm/prod
