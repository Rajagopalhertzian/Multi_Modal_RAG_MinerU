variable "environment" {
  description = "Environment name"
  type        = string
}

variable "queue_name" {
  description = "Name of the main queue"
  type        = string
  default     = "ingest"
}

variable "dlq_name" {
  description = "Name of the dead letter queue"
  type        = string
  default     = "ingest-dlq"
}

variable "visibility_timeout" {
  description = "Visibility timeout in seconds"
  type        = number
  default     = 3600
}

variable "max_receive_count" {
  description = "Max receive count before moving to DLQ"
  type        = number
  default     = 3
}