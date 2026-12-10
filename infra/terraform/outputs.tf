output "roles_kubernetes" {
  description = "Rôles Vault des pods (ServiceAccount aipm de chaque namespace)"
  value       = [for r in vault_kubernetes_auth_backend_role.app : r.role_name]
}

output "role_jenkins" {
  description = "Rôle AppRole de Jenkins (role_id : vault read auth/approle/role/jenkins/role-id)"
  value       = vault_approle_auth_backend_role.jenkins.role_name
}

output "depots_docker_hub" {
  value = [for d in docker_hub_repository.aipm : "docker.io/${d.namespace}/${d.name}"]
}
