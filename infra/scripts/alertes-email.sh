#!/bin/sh
# =============================================================================
# Envoi des alertes Prometheus par e-mail : configure Alertmanager (objet Secret
# « alertmanager-aipm » du namespace monitoring). À lancer par un Owner, kubectl configuré :
#
#   sh infra/scripts/alertes-email.sh
#
# Pourquoi pas Vault ici : l'alerte la plus importante est « Vault scellé ». Alertmanager doit
# donc pouvoir démarrer sans lui. Le Secret est chiffré au repos par K3s, comme celui de Grafana.
# =============================================================================
set -eu

demander() { printf '%s : ' "$1" >&2; read -r v; printf '%s' "$v"; }
masque() { printf '%s : ' "$1" >&2; stty -echo 2>/dev/null || true; read -r v; stty echo 2>/dev/null || true; printf '\n' >&2; printf '%s' "$v"; }
yaml() { printf "'%s'" "$(printf '%s' "$1" | sed "s/'/''/g")"; }     # chaîne YAML entre apostrophes

hote="${SMTP_HOTE:-$(demander 'Serveur SMTP (ex. smtp.gmail.com)')}"
port="${SMTP_PORT:-$(demander 'Port (587 = STARTTLS, 465 = TLS)')}"
user="${SMTP_USER:-$(demander 'Identifiant SMTP')}"
pass="${SMTP_PASS:-$(masque "Mot de passe d'application SMTP")}"
de="${SMTP_DE:-$(demander 'Adresse expéditrice')}"
a="${SMTP_A:-$(demander 'Destinataires, séparés par des virgules')}"

cat <<EOF | kubectl -n monitoring create secret generic alertmanager-aipm \
  --from-file=alertmanager.yaml=/dev/stdin --dry-run=client -o yaml | kubectl apply --server-side --force-conflicts -f -
global:
  smtp_smarthost: $(yaml "$hote:$port")
  smtp_from: $(yaml "$de")
  smtp_auth_username: $(yaml "$user")
  smtp_auth_password: $(yaml "$pass")
  smtp_require_tls: true
route:
  receiver: email
  group_by: [alertname, namespace]
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 12h
  routes:
    - { receiver: silence, matchers: ['alertname =~ "Watchdog|InfoInhibitor"'] }
    - { receiver: silence, matchers: ['severity = "info"'] }
    - { receiver: email, matchers: ['severity = "critical"'], repeat_interval: 4h }
receivers:
  - name: silence
  - name: email
    email_configs:
      - to: $(yaml "$a")
        send_resolved: true
        headers:
          Subject: '[AIPM] {{ .Status | toUpper }} {{ .CommonLabels.severity }} : {{ .CommonLabels.alertname }}'
inhibit_rules:
  - source_matchers: ['severity = "critical"']
    target_matchers: ['severity = "warning"']
    equal: [alertname, namespace]
EOF
echo "Alertmanager relit sa configuration en une à deux minutes."
