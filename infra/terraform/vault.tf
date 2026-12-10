# =============================================================================
# Structure de Vault : moteur de secrets, authentifications (Kubernetes pour les pods,
# userpass pour les Owners), politiques, rôles, audit.
# Les VALEURS des secrets ne passent jamais par Terraform (infra/scripts/vault-secrets.sh).
# =============================================================================

# Moteur clé/valeur versionné : historique et retour arrière de chaque secret.
resource "vault_mount" "kv" {
  path        = "kv"
  type        = "kv"
  options     = { version = "2" }
  description = "Secrets AIPM (aipm/<env>/...)"
}

resource "vault_kv_secret_backend_v2" "kv" {
  mount                = vault_mount.kv.path
  max_versions         = 10
  delete_version_after = 0
}

# Comptes nominatifs des Owners (mots de passe définis à la main, jamais dans Git).
resource "vault_auth_backend" "userpass" {
  type = "userpass"
}

# Les pods AIPM s'authentifient avec leur ServiceAccount Kubernetes (aucun secret d'amorçage).
# Vault tourne dans le cluster : il valide les jetons avec son propre ServiceAccount (authDelegator).
resource "vault_auth_backend" "kubernetes" {
  type = "kubernetes"
}

resource "vault_kubernetes_auth_backend_config" "k3s" {
  backend         = vault_auth_backend.kubernetes.path
  kubernetes_host = "https://kubernetes.default.svc"
}

# --- Politiques ---------------------------------------------------------------
resource "vault_policy" "app" {
  for_each = toset(var.environnements)
  name     = "aipm-${each.key}"
  policy   = templatefile("${path.module}/policies/app.hcl.tftpl", { env = each.key })
}

resource "vault_policy" "iac" {
  name   = "iac"
  policy = file("${path.module}/policies/iac.hcl")
}

resource "vault_policy" "owner" {
  name   = "owner"
  policy = file("${path.module}/policies/owner.hcl")
}

# --- Rôles ----------------------------------------------------------------------
# Pods d'un environnement : ServiceAccount « aipm » du namespace aipm-<env>, et lui seul.
resource "vault_kubernetes_auth_backend_role" "app" {
  for_each                         = toset(var.environnements)
  backend                          = vault_auth_backend.kubernetes.path
  role_name                        = "aipm-${each.key}"
  bound_service_account_names      = ["aipm"]
  bound_service_account_namespaces = ["aipm-${each.key}"]
  audience                         = "https://kubernetes.default.svc.cluster.local" # jetons de pods uniquement
  token_policies                   = [vault_policy.app[each.key].name]
  token_ttl                        = 900
  token_max_ttl                    = 3600
}

# --- Audit : chaque accès à un secret est journalisé ----------------------------
resource "vault_audit" "fichier" {
  type = "file"

  options = {
    file_path = "/vault/audit/audit.log"
    log_raw   = "false"
  }
}
