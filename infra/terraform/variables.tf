variable "aws_region" {
  description = "AWS region for deployment"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "vpc_cidr" {
  description = "CIDR block for VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidrs" {
  description = "CIDR blocks for public subnets"
  type        = list(string)
  default     = ["10.0.1.0/24", "10.0.2.0/24"]
}

variable "private_subnet_cidrs" {
  description = "CIDR blocks for private subnets"
  type        = list(string)
  default     = ["10.0.11.0/24", "10.0.12.0/24"]
}

variable "database_subnet_cidrs" {
  description = "CIDR blocks for database subnets"
  type        = list(string)
  default     = ["10.0.21.0/24", "10.0.22.0/24"]
}

variable "availability_zones" {
  description = "Availability zones for subnets"
  type        = list(string)
  default     = ["us-east-1a", "us-east-1b"]
}

variable "nat_gateway_enabled" {
  description = "Enable NAT Gateway for private subnet internet access"
  type        = bool
  default     = true
}

# Database Configuration
variable "db_instance_class" {
  description = "RDS instance class"
  type        = string
  default     = "db.r6g.xlarge"
}

variable "db_allocated_storage" {
  description = "Allocated storage for RDS (GB)"
  type        = number
  default     = 100
}

variable "db_username" {
  description = "Database username"
  type        = string
  default     = "mmrag"
}

variable "db_password" {
  description = "Database password (use secrets manager in production)"
  type        = string
  sensitive   = true
}

variable "db_name" {
  description = "Database name"
  type        = string
  default     = "mmrag"
}

variable "backup_retention_period" {
  description = "RDS backup retention period in days"
  type        = number
  default     = 7
}

variable "deletion_protection" {
  description = "Enable deletion protection for RDS"
  type        = bool
  default     = true
}

variable "multi_az" {
  description = "Enable Multi-AZ deployment for RDS"
  type        = bool
  default     = true
}

# API Service Configuration
variable "api_cpu" {
  description = "CPU units for API service"
  type        = number
  default     = 1024
}

variable "api_memory" {
  description = "Memory (MiB) for API service"
  type        = number
  default     = 2048
}

variable "api_desired_count" {
  description = "Desired count for API service"
  type        = number
  default     = 2
}

variable "api_min_count" {
  description = "Minimum count for API service autoscaling"
  type        = number
  default     = 2
}

variable "api_max_count" {
  description = "Maximum count for API service autoscaling"
  type        = number
  default     = 6
}

# Web Service Configuration
variable "web_cpu" {
  description = "CPU units for Web service"
  type        = number
  default     = 256
}

variable "web_memory" {
  description = "Memory (MiB) for Web service"
  type        = number
  default     = 512
}

variable "web_desired_count" {
  description = "Desired count for Web service"
  type        = number
  default     = 2
}

variable "web_min_count" {
  description = "Minimum count for Web service autoscaling"
  type        = number
  default     = 2
}

variable "web_max_count" {
  description = "Maximum count for Web service autoscaling"
  type        = number
  default     = 4
}

# Worker Service Configuration
variable "worker_cpu" {
  description = "CPU units for Worker service"
  type        = number
  default     = 4096
}

variable "worker_memory" {
  description = "Memory (MiB) for Worker service"
  type        = number
  default     = 16384
}

variable "worker_max_count" {
  description = "Maximum count for Worker service autoscaling"
  type        = number
  default     = 10
}

# Qdrant Configuration
variable "qdrant_cpu" {
  description = "CPU units for Qdrant service"
  type        = number
  default     = 2048
}

variable "qdrant_memory" {
  description = "Memory (MiB) for Qdrant service"
  type        = number
  default     = 8192
}

variable "qdrant_replica_count" {
  description = "Number of Qdrant replicas"
  type        = number
  default     = 1
}

# LLM Configuration
variable "llm_provider" {
  description = "LLM provider (groq, bedrock, openai, anthropic, local)"
  type        = string
  default     = "groq"
}

variable "llm_model" {
  description = "LLM model name"
  type        = string
  default     = "llama-3.3-70b-versatile"
}

variable "groq_api_key" {
  description = "Groq API key"
  type        = string
  sensitive   = true
  default     = ""
}

variable "anthropic_api_key" {
  description = "Anthropic API key"
  type        = string
  sensitive   = true
  default     = ""
}

variable "openai_api_key" {
  description = "OpenAI API key"
  type        = string
  sensitive   = true
  default     = ""
}

variable "openai_base_url" {
  description = "OpenAI base URL (for local/vLLM)"
  type        = string
  default     = ""
}

# Embedding Configuration
variable "embed_model" {
  description = "Embedding model name"
  type        = string
  default     = "BAAI/bge-m3"
}

variable "embed_provider" {
  description = "Embedding provider (local, bedrock, cohere, openai)"
  type        = string
  default     = "local"
}

variable "cohere_api_key" {
  description = "Cohere API key"
  type        = string
  sensitive   = true
  default     = ""
}

# MinerU Configuration
variable "mineru_tier" {
  description = "MinerU tier (flash, basic, standard, advanced)"
  type        = string
  default     = "flash"
}

# Security
variable "certificate_arn" {
  description = "ACM certificate ARN for HTTPS"
  type        = string
  default     = ""
}

variable "allowed_cidrs" {
  description = "Allowed CIDR blocks for ALB access"
  type        = list(string)
  default     = ["10.0.0.0/8", "192.168.0.0/16"]
}

variable "secrets_manager_arns" {
  description = "Secrets Manager ARNs for application secrets"
  type        = list(string)
  default     = []
}

variable "bedrock_model_arns" {
  description = "Bedrock model ARNs for IAM policy"
  type        = list(string)
  default     = []
}