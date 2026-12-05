variable "environment" {
  description = "Environment name"
  type        = string
}

variable "cluster_name" {
  description = "ECS cluster name"
  type        = string
}

variable "service_name" {
  description = "ECS service name"
  type        = string
}

variable "sqs_queue_url" {
  description = "SQS queue URL for scaling metrics"
  type        = string
}

variable "min_capacity" {
  description = "Minimum capacity"
  type        = number
  default     = 0
}

variable "max_capacity" {
  description = "Maximum capacity"
  type        = number
}

variable "target_queue_depth" {
  description = "Target queue depth per worker"
  type        = number
  default     = 10
}

variable "scheduled_scaling_enabled" {
  description = "Enable scheduled scaling"
  type        = bool
  default     = false
}