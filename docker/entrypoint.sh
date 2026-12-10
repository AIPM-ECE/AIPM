#!/bin/sh
# Point d'entrée commun des images Python AIPM.
#
# Les secrets ne sont JAMAIS dans l'image ni dans `docker inspect` : Vault Agent les écrit
# au démarrage dans un volume en RAM, un fichier par variable : /vault/secrets sur Kubernetes,
# /run/secrets/aipm en local et en CI (valeur par défaut ; voir AIPM_SECRETS_DIR). Ce script les charge dans l'environnement du seul processus
# applicatif, puis lui passe la main (exec : PID 1, signaux transmis, arrêt propre).
#
#   /run/secrets/aipm/LLM_API_KEY   ->  LLM_API_KEY=<contenu du fichier>
set -eu

dir="${AIPM_SECRETS_DIR:-/run/secrets/aipm}"

if [ -d "$dir" ]; then
  for f in "$dir"/*; do
    [ -f "$f" ] || continue
    name="$(basename "$f")"
    case "$name" in
      [!A-Z_]* | *[!A-Z0-9_]*)
        echo "aipm-entrypoint: fichier ignoré (nom de variable invalide) : $name" >&2
        continue
        ;;
    esac
    value="$(cat "$f")"
    export "$name=$value"
  done
  unset f name value
elif [ "${AIPM_REQUIRE_SECRETS:-0}" = "1" ]; then
  echo "aipm-entrypoint: $dir absent alors que AIPM_REQUIRE_SECRETS=1, arrêt." >&2
  exit 1
fi

exec "$@"
