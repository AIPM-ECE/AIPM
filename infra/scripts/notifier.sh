#!/bin/sh
# =============================================================================
# Alertes par tickets GitHub (aucun serveur d'e-mail) : GitHub écrit lui-même à la personne
# assignée, à l'ouverture, à chaque commentaire et à la fermeture du ticket.
#
#   sh infra/scripts/notifier.sh ouvrir "Titre" "Corps"     # déjà ouvert : rien (pas de doublon)
#   sh infra/scripts/notifier.sh relancer "Titre" "Corps"   # déjà ouvert : ajoute un commentaire
#   sh infra/scripts/notifier.sh fermer "Titre" "Message"   # aucun ticket ouvert : rien
#
# Entrées : GH_TOKEN (permission issues: write), GITHUB_REPOSITORY, ALERTES_GITHUB (comptes GitHub
# séparés par des virgules). Le dépôt est public, donc les tickets aussi : les adresses IP sont
# masquées. Un envoi raté est signalé mais n'échoue jamais le workflow.
# =============================================================================
set -u
action="$1"; titre="$2"
corps=$(printf '%s' "${3:-}" | sed -E 's/([0-9]{1,3}\.){3}[0-9]{1,3}/[ip]/g')
depot="$GITHUB_REPOSITORY"
rate() { echo "::warning::Ticket « $titre » non mis à jour ($1)."; exit 0; }

# Titre passé par l'environnement : jamais interprété comme du code jq.
numero=$(TITRE="$titre" gh issue list -R "$depot" --label alerte --state open --limit 100 \
  --json number,title --jq 'map(select(.title == env.TITRE))[0].number // empty') || rate "lecture"

case "$action" in
  ouvrir | relancer)
    if [ -z "$numero" ]; then
      gh label create alerte -R "$depot" --color B60205 --description "Ouvert et fermé automatiquement" --force >/dev/null || rate "étiquette"
      gh issue create -R "$depot" --title "$titre" --body "$corps" --label alerte --assignee "$ALERTES_GITHUB" || rate "création"
    elif [ "$action" = relancer ]; then
      gh issue comment "$numero" -R "$depot" --body "$corps" || rate "commentaire"
    else
      echo "Ticket déjà ouvert : #$numero"
    fi
    ;;
  fermer)
    [ -n "$numero" ] || exit 0
    gh issue close "$numero" -R "$depot" --comment "${corps:-Retour à la normale.}" || rate "fermeture"
    ;;
  *) echo "Action inconnue : $action" >&2; exit 2 ;;
esac
