variable "environnements" {
  description = "Environnements applicatifs (namespaces aipm-<env> du cluster K3s)"
  type        = list(string)
  default     = ["staging", "prod"]
}

variable "dockerhub_namespace" {
  description = "Compte ou organisation Docker Hub qui héberge les images"
  type        = string
}

variable "dockerhub_prive" {
  description = "Dépôts privés (false : images publiques, sans aucun secret à l'intérieur)"
  type        = bool
  default     = false
}
