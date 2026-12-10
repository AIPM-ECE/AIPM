#!/usr/bin/env bash
# Crée les secrets d'amorçage de la chaîne CI/CD locale (dossier secrets/, ignoré par Git).
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p secrets && chmod 700 secrets
alea() { LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c "${1:-32}"; }
[ -s secrets/jenkins_admin_password ] || alea 24 > secrets/jenkins_admin_password
[ -s secrets/sonar_db_password ]      || alea 32 > secrets/sonar_db_password
for f in vault_role_id vault_secret_id; do
  if [ ! -s "secrets/$f" ]; then
    read -r -s -p "Valeur de $f (docs/EXPLOITATION.md, étape 3.5 ; vide si pas encore connu) : " v; echo
    printf '%s' "$v" > "secrets/$f"
  fi
done
chmod 600 secrets/*
echo "Secrets prêts. Mot de passe admin Jenkins : secrets/jenkins_admin_password"
