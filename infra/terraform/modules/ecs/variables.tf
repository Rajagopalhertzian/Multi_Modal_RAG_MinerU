variable "environment" {
  description = "Environment name"
  type        = string
}

variable "vpc_id" {
  description = "VPC ID"
  type        = string
}

variable "private_subnet_ids" {
  description = "Private subnet IDs"
  type        = list(string)
}

variable "security_group_ids" {
  description = "Security group IDs"
  type        = list(string)
}

# API Configuration
variable "api_image_uri" {
  description = "API container image URI"
  type        = string
}

variable "api_cpu" {
  description = "API CPU units"
  type        = number
}

variable "api_memory" {
  description = "API memory (MiB)"
  type        = number
}

variable "api_desired_count" {
  description = "API desired count"
  type        = number
}

variable "api_min_count" {
  description = "API minimum count"
  type        = number
}

variable "api_max_count" {
  description = "API maximum count"
  type        = number
}

# Web Configuration
variable "web_image_uri" {
  description = "Web container image URI"
  type        = string
}

variable "web_cpu" {
  description = "Web CPU units"
  type        = number
}

variable "web_memory" {
  description = "Web memory (MiB)"
  type        = number
}

variable "web_desired_count" {
  description = "Web desired count"
  type        = number
}

variable "web_min_count" {
  description = "Web minimum count"
  type        = number
}

variable "web_max_count" {
  description = "Web maximum count"
  type        = number
}

# Worker Configuration
variable "worker_image_uri" {
  description = "Worker container image URI"
  type        = string
}

variable "worker_cpu" {
  description = "Worker CPU units"
  type        = number
}

variable "worker_memory" {
  description = "Worker memory (MiB)"
  type        = number
}

variable "worker_min_count" {
  description = "Worker minimum count"
  type        = number
  default     = 0
}

variable "worker_max_count" {
  description = "Worker maximum count"
  type        = number
}

# Service Configuration
variable "database_url" {
  description = "Database URL"
  type        = string
}

variable "database_url_secret_arn" {
  description = "Database URL secret ARN"
  type        = string
}

variable "qdrant_url" {
  description = "Qdrant URL"
  type        = string
}

variable "sqs_queue_url" {
  description = "SQS queue URL"
  type        = string
}

variable "sqs_dlq_url" {
  description = "SQS DLQ URL"
  type        = string
}

variable "s3_raw_bucket" {
  description = "S3 raw bucket name"
  type        = string
}

variable "s3_parsed_bucket" {
  description = "S3 parsed bucket name"
  type        = string
}

variable "aws_region" {
  description = "AWS region"
  type        = string
}

# LLM Configuration
variable "llm_provider" {
  description = "LLM provider"
  type        = string
}

variable "llm_model" {
  description = "LLM model"
  type        = string
}

variable "groq_api_key" {
  description = "Groq API key"
  type        = string
  sensitive   = true
}

variable "anthropic_api_key" {
  description = "Anthropic API key"
  type        = string
  sensitive   = true
}

variable "openai_api_key" {
  description = "OpenAI API key"
  type        = string
  sensitive   = true
}

variable "openai_base_url" {
  description = "OpenAI base URL"
  type        = string
}

# Embedding Configuration
variable "embed_model" {
  description = "Embedding model"
  type        = string
}

variable "embed_provider" {
  description = "Embedding provider"
  type        = string
}

variable "cohere_api_key" {
  description = "Cohere API key"
  type        = string
  sensitive   = true
}

# MinerU Configuration
variable "mineru_tier" {
  description = "MinerU tier"
  type        = string
}

# IAM Roles
variable "execution_role_arn" {
  description = "ECS execution role ARN"
  type        = string
}

variable "api_task_role_arn" {
  description = "API task role ARN"
  type        = string
}

variable "web_task_role_arn" {
  description = "Web task role ARN"
  type        = string
}

variable "worker_task_role_arn" {
  description = "Worker task role ARN"
  type        = string
}

# EFS for Models
variable "models_efs_file_system_id" {
  description = "EFS file system ID for models"
  type        = string
}

variable "models_efs_access_point_id" {
  description = "EFS access point ID for models"
  type        = string
}

# ALB Target Groups
variable "target_group_api_arn" {
  description = "API target group ARN"
  type        = string
}

variable "target_group_web_arn" {
  description = "Web target group ARN"
  type        = string
}

# Logging
variable "log_group_name" {
  description = "CloudWatch log group name"
  type        = string
}

variable "allowed_cidrs" {
  description = "Allowed CIDR blocks"
  type        = list(string)
  default     = ["10.0.0.0/8"]
}