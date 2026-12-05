variable "environment" {
  description = "Environment name"
  type        = string
}

variable "ecr_repositories" {
  description = "ECR repository ARNs"
  type        = list(string)
}

variable "s3_buckets" {
  description = "S3 bucket ARNs"
  type        = list(string)
}

variable "sqs_queues" {
  description = "SQS queue ARNs"
  type        = list(string)
}

variable "secrets_manager_arns" {
  description = "Secrets Manager ARNs"
  type        = list(string)
  default     = []
}

variable "bedrock_model_arns" {
  description = "Bedrock model ARNs"
  type        = list(string)
  default     = []
}