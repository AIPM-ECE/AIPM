variable "environnements" {
  description = "Environnements applicatifs (namespaces aipm-<env> du cluster K3s)"
  type        = list(string)
  default     = ["staging", "prod"]
}
