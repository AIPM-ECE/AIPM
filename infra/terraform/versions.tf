terraform {
  required_version = ">= 1.9"

  required_providers {
    vault = {
      source  = "hashicorp/vault"
      version = "~> 5.14"
    }
  }

  # État local, sur le poste de l'Owner qui applique (terraform.tfstate, ignoré par Git). Il ne
  # contient que de la structure (montages, politiques, rôles), aucune valeur secrète.
  backend "local" {}
}
