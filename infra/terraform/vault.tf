# =============================================================================
# Structure de Vault : moteur de secrets, authentifications (Kubernetes pour les pods,
# AppRole pour Jenkins, userpass pour les Owners), politiques, rôles, audit.
# Les VALEURS des secrets ne passent jamais par Terraform (infra/scripts/vault-secrets.sh).
# =============================================================================

# Moteur clé/valeur versionné : historique et retour arrière de chaque secret.
resource "vault_mount" "kv" {
  path        = "kv"
  type        = "kv"
  options     = { version = "2" }
  description = "Secrets AIPM (aipm/<env>/...) et de la chaîne CI/CD (ci/...)"
}

resource "vault_kv_secret_backend_v2" "kv" {
  mount                = vault_mount.kv.path
  max_versions         = 10
  delete_version_after = 0
}

resource "vault_auth_backend" "approle" {
  type = "approle"
  tune {
    default_lease_ttl = "1h"
    max_lease_ttl     = "24h"
  }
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

resource "vault_policy" "jenkins_ci" {
  name   = "jenkins-ci"
  policy = file("${path.module}/policies/jenkins-ci.hcl")
}

resource "vault_policy" "jenkins_iac" {
  name   = "jenkins-iac"
  policy = file("${path.module}/policies/jenkins-iac.hcl")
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

# Jenkins : lecture des secrets de CI (Docker Hub, SonarQube, GitHub, SSH, Kubernetes) et IaC.
# Jeton de 30 min (durée d'un pipeline) ; secret_id de 30 jours (rotation mensuelle, runbook).
resource "vault_approle_auth_backend_role" "jenkins" {
  backend            = vault_auth_backend.approle.path
  role_name          = "jenkins"
  token_policies     = [vault_policy.jenkins_ci.name, vault_policy.jenkins_iac.name]
  token_ttl          = 1800
  token_max_ttl      = 5400
  secret_id_ttl      = 2592000
  secret_id_num_uses = 0
}

# --- Audit : chaque accès à un secret est journalisé ----------------------------
resource "vault_audit" "fichier" {
  type = "file"

  options = {
    file_path = "/vault/audit/audit.log"
    log_raw   = "false"
  }
}
