# Dépôts Docker Hub des images AIPM.
locals {
  depots = {
    "aipm-api"       = "API FastAPI d'AIPM (assistant IA de gestion de projet, ECE)"
    "aipm-ingestion" = "Indexation des sources validées d'AIPM"
    "aipm-frontend"  = "Interface Next.js d'AIPM"
  }
}

resource "docker_hub_repository" "aipm" {
  for_each         = local.depots
  namespace        = var.dockerhub_namespace
  name             = each.key
  description      = each.value
  full_description = "Image construite et publiée par le pipeline Jenkins d'AIPM (https://github.com/AIPM-ECE/AIPM). Aucun secret dans l'image : configuration injectée à l'exécution depuis Vault."
  private          = var.dockerhub_prive

  # Les étiquettes de version (<branche>-<build>-<sha>) sont immuables : impossible d'écraser
  # une image déjà déployée. Les étiquettes mobiles « develop » et « main » restent modifiables.
  immutable_tags_settings = {
    enabled = true
    rules   = ["^(develop|main)-[0-9]+-[0-9a-f]{12}$"]
  }
}
