#!/bin/sh
# =============================================================================
# E-mail des workflows GitHub Actions :   sh infra/scripts/notifier.sh "Sujet" "Corps"
#
# Serveur, identifiants et destinataires viennent des secrets GitHub SMTP_* : aucune adresse
# dans ce dépôt public. Sans SMTP_HOTE, rien n'est envoyé. Un envoi raté est signalé mais
# n'échoue jamais le workflow.
# =============================================================================
set -eu
if [ -z "${SMTP_HOTE:-}" ]; then echo "Secrets SMTP_* absents : pas d'e-mail."; exit 0; fi

umask 077
msg="$(mktemp)"; trap 'rm -f "$msg"' EXIT
{
  printf 'From: AIPM <%s>\r\nTo: %s\r\n' "$SMTP_DE" "$SMTP_A"
  printf 'Subject: =?UTF-8?B?%s?=\r\n' "$(printf '[AIPM] %s' "$1" | base64 | tr -d '\n')"
  printf 'Date: %s\r\nMIME-Version: 1.0\r\n' "$(date -R)"
  printf 'Content-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n'
  printf '%s\n' "${2:-}" | base64
} > "$msg"

# 465 : TLS dès la connexion ; sinon STARTTLS obligatoire (jamais d'envoi en clair).
if [ "$SMTP_PORT" = "465" ]; then proto=smtps; else proto=smtp; fi
ech() { printf '%s' "$1" | sed 's/[\\"]/\\&/g'; }
# Identifiants passés sur l'entrée standard : invisibles dans la liste des processus.
if {
  printf 'user = "%s:%s"\n' "$(ech "$SMTP_USER")" "$(ech "$SMTP_PASS")"
  printf '%s\n' "$SMTP_A" | tr ',' '\n' | sed 's/^ *//; s/ *$//; /^$/d; s/.*/mail-rcpt = "&"/'
} | curl -sS --max-time 30 --ssl-reqd --config - \
  --url "$proto://$SMTP_HOTE:$SMTP_PORT" --mail-from "$SMTP_DE" --upload-file "$msg"; then
  echo "Notification envoyée par e-mail."
else
  echo "::warning::Notification par e-mail non envoyée (vérifier les secrets SMTP_*)."
fi
