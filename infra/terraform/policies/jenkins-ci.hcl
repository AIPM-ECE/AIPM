# Jenkins (CI/CD) : jetons Docker Hub, SonarQube, GitHub, clé SSH et accès Kubernetes de déploiement.
# Ne peut PAS lire les secrets applicatifs (kv/aipm/*).
path "kv/data/ci/*" {
  capabilities = ["read"]
}
