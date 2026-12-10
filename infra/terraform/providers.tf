# VAULT_ADDR et VAULT_TOKEN viennent de l'environnement : jeton root au premier lancement (révoqué
# ensuite), puis jeton personnel d'un Owner (vault login -method=userpass).
provider "vault" {}
