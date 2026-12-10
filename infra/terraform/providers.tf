# Vault : VAULT_ADDR et VAULT_TOKEN fournis par l'environnement (Jenkins : login AppRole ;
# premier lancement : jeton root du bootstrap, révoqué ensuite).
provider "vault" {}

# Docker Hub : DOCKER_USERNAME / DOCKER_PASSWORD (jeton PAT « Read, Write, Delete ») lus dans
# l'environnement, injectés par Jenkins depuis Vault (kv/ci/dockerhub). Jamais en clair ici.
provider "docker" {}
