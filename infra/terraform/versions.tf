terraform {
  required_version = ">= 1.9"

  required_providers {
    vault = {
      source  = "hashicorp/vault"
      version = "~> 5.14"
    }
    docker = {
      source  = "docker/docker"
      version = "~> 0.8"
    }
  }

  # État local stocké dans le volume persistant de Jenkins ; chemin passé à l'init :
  #   terraform init -backend-config="path=$JENKINS_HOME/tfstate/aipm/terraform.tfstate"
  # Aucune valeur secrète n'est gérée par Terraform (voir README) : l'état ne contient que de la
  # structure (montages, politiques, rôles, dépôts). Évolution : backend distant chiffré (HCP Terraform).
  backend "local" {}
}
