{{/* Étiquettes communes à toutes les ressources. */}}
{{- define "aipm.labels" -}}
app.kubernetes.io/part-of: aipm
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version }}
aipm.ece/env: {{ .Values.env }}
{{- end }}

{{/* Sélecteur d'un composant : include "aipm.selecteur" (dict "c" "api" "root" $) */}}
{{- define "aipm.selecteur" -}}
app.kubernetes.io/name: aipm-{{ .c }}
app.kubernetes.io/instance: {{ .root.Release.Name }}
{{- end }}

{{/* Référence d'image : dépôt@digest (immuable), sinon dépôt:tag. */}}
{{- define "aipm.image" -}}
{{- if .digest -}}
{{ .repository }}@{{ .digest }}
{{- else -}}
{{ required (printf "image %s : digest ou tag obligatoire" .repository) .tag | printf "%s:%s" .repository }}
{{- end -}}
{{- end }}

{{/* Contexte de sécurité du pod (Pod Security Standards « restricted »). */}}
{{- define "aipm.securitePod" -}}
runAsNonRoot: true
runAsUser: {{ .uid }}
runAsGroup: {{ .uid }}
fsGroup: {{ .uid }}
fsGroupChangePolicy: OnRootMismatch
seccompProfile:
  type: RuntimeDefault
{{- end }}

{{/* Contexte de sécurité d'un conteneur. */}}
{{- define "aipm.securiteConteneur" -}}
allowPrivilegeEscalation: false
readOnlyRootFilesystem: true
capabilities:
  drop: ["ALL"]
{{- end }}

{{/*
Annotations Vault Agent Injector : un conteneur d'init s'authentifie auprès de Vault avec le
ServiceAccount du pod (méthode kubernetes), écrit un fichier par secret dans /vault/secrets
(volume en mémoire), puis s'arrête. preserve-secret-case est indispensable : par défaut
l'injecteur met les noms de fichiers en minuscules, or l'entrypoint attend LLM_API_KEY, etc. Aucun secret dans un objet Secret Kubernetes ni dans etcd.
Usage : include "aipm.vault" (dict "root" $ "secrets" (list (dict "n" "LLM_API_KEY" "p" "llm" "k" "api_key")))
Champs d'un secret : n = fichier/variable, p = chemin sous kv/aipm/<env>, k = clé,
avant / apres = texte autour de la valeur, url = true pour l'échapper (URL ; urlquery écrit « + » pour une espace, que PostgreSQL lirait tel quel).
*/}}
{{- define "aipm.vault" -}}
{{- $base := printf "%s/%s" .root.Values.vault.cheminKv .root.Values.env -}}
vault.hashicorp.com/agent-inject: "true"
vault.hashicorp.com/agent-pre-populate-only: "true"
vault.hashicorp.com/agent-init-first: "true"
vault.hashicorp.com/preserve-secret-case: "true"
vault.hashicorp.com/role: {{ printf "aipm-%s" .root.Values.env | quote }}
vault.hashicorp.com/agent-requests-cpu: {{ .root.Values.vaultAgent.requeteCpu | quote }}
vault.hashicorp.com/agent-limits-mem: {{ .root.Values.vaultAgent.limiteMemoire | quote }}
{{- range .secrets }}
vault.hashicorp.com/agent-inject-secret-{{ .n }}: {{ printf "%s/%s" $base .p | quote }}
vault.hashicorp.com/agent-inject-template-{{ .n }}: |
  {{ "{{-" }} with secret "{{ $base }}/{{ .p }}" {{ "-}}" }}{{ .avant | default "" }}{{ "{{" }} .Data.data.{{ .k }}{{ if .url }} | urlquery | replaceAll "+" "%20"{{ end }} {{ "}}" }}{{ .apres | default "" }}{{ "{{- end -}}" }}
{{- end }}
{{- end }}

{{/* Secrets de l'API et de l'ingestion. LLM_API_KEY ne vient de Vault que pour un fournisseur
externe (api.llm.cleInterne vide) ; le modèle local n'en vérifie aucune. */}}
{{- define "aipm.secretsApi" -}}
{{- $secrets := list
  (dict "n" "DATABASE_URL" "p" "db" "k" "password" "url" true "avant" "postgresql+psycopg://aipm:" "apres" "@aipm-db:5432/aipm")
  (dict "n" "MINIO_ACCESS_KEY" "p" "objets" "k" "root_user")
  (dict "n" "MINIO_SECRET_KEY" "p" "objets" "k" "root_password")
  (dict "n" "JWT_SECRET" "p" "jwt" "k" "secret")
  (dict "n" "ADMIN_EMAIL" "p" "admin" "k" "email")
  (dict "n" "ADMIN_MOT_DE_PASSE" "p" "admin" "k" "password")
  (dict "n" "ENTRA_TENANT_ID" "p" "entra" "k" "tenant_id")
  (dict "n" "ENTRA_CLIENT_ID" "p" "entra" "k" "client_id")
  (dict "n" "ENTRA_CLIENT_SECRET" "p" "entra" "k" "client_secret") }}
{{- if not .Values.api.llm.cleInterne }}
{{- $secrets = prepend $secrets (dict "n" "LLM_API_KEY" "p" "llm" "k" "api_key") }}
{{- end }}
{{- $secrets | toJson -}}
{{- end }}
