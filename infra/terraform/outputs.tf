output "roles_kubernetes" {
  description = "Rôles Vault des pods (ServiceAccount aipm de chaque namespace)"
  value       = [for r in vault_kubernetes_auth_backend_role.app : r.role_name]
}
