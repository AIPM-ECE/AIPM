#!/bin/sh
# =============================================================================
# Surveillance périodique (workflow .github/workflows/surveillance.yml) :
#
#   sh infra/scripts/surveiller.sh site <nom> <url>   # le site répond-il, vu d'Internet ?
#   sh infra/scripts/surveiller.sh alertes            # alertes Prometheus en cours (kubectl configuré)
#
# Chaque problème ouvre un ticket GitHub (notifier.sh), fermé dès qu'il disparaît.
# =============================================================================
set -eu
ici=$(dirname "$0")
PREFIXE="Alerte serveur : "
AM=/api/v1/namespaces/monitoring/services/http:kube-prometheus-stack-alertmanager:9093/proxy/api/v2/alerts

case "${1:-}" in
  site)
    titre="Site injoignable : $2"
    for essai in 1 2 3; do
      code=$(curl -s -o /dev/null -m 15 -w '%{http_code}' "$3") || true
      if [ "$code" = 200 ]; then
        echo "$2 : OK"
        sh "$ici/notifier.sh" fermer "$titre" "Le site répond de nouveau."
        exit 0
      fi
      echo "$2 : réponse $code (essai $essai sur 3)"
      if [ "$essai" -lt 3 ]; then sleep "${PAUSE:-20}"; fi
    done
    sh "$ici/notifier.sh" ouvrir "$titre" "$3 ne répond pas correctement (code $code, 000 = aucune réponse ou certificat invalide). Runbook : docs/EXPLOITATION.md, section 5."
    ;;
  alertes)
    f=$(mktemp); trap 'rm -f "$f" "$f.noms"' EXIT
    kubectl get --raw "$AM?active=true&silenced=false&inhibited=false" > "$f"
    jq -r '[.[] | select(.labels.severity == "critical" or .labels.severity == "warning")
            | select(.labels.alertname != "Watchdog")] | map(.labels.alertname) | unique[]' "$f" > "$f.noms"
    echo "Alertes en cours : $(tr '\n' ' ' < "$f.noms")"
    while read -r nom; do
      # Résumé seulement : les descriptions complètes restent dans Alertmanager (tickets publics).
      corps=$(NOM="$nom" jq -r '.[] | select(.labels.alertname == env.NOM)
        | "- **\(.labels.severity)** \(.labels.namespace // "serveur") : \(.annotations.summary // .labels.alertname) (depuis \(.startsAt[0:16]) UTC)"' "$f" | sort -u | head -20)
      sh "$ici/notifier.sh" ouvrir "$PREFIXE$nom" "$corps" < /dev/null
    done < "$f.noms"
    # Tickets dont l'alerte a disparu
    PREFIXE="$PREFIXE" gh issue list -R "$GITHUB_REPOSITORY" --label alerte --state open --limit 100 --json title \
      --jq '.[].title | select(startswith(env.PREFIXE)) | ltrimstr(env.PREFIXE)' | while read -r nom; do
      grep -qxF -- "$nom" "$f.noms" || sh "$ici/notifier.sh" fermer "$PREFIXE$nom" "L'alerte a disparu." < /dev/null
    done
    ;;
  *) echo "Usage : surveiller.sh site <nom> <url> | alertes" >&2; exit 2 ;;
esac
