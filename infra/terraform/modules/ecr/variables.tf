variable "environment" {
  description = "Environment name"
  type        = string
}

variable "repositories" {
  description = "List of repository names to create"
  type        = list(string)
  default     = ["api", "web", "worker"]
}