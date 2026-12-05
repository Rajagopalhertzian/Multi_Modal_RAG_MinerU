variable "environment" {
  description = "Environment name"
  type        = string
}

variable "vpc_id" {
  description = "VPC ID"
  type        = string
}

variable "private_subnet_ids" {
  description = "Private subnet IDs for mount targets"
  type        = list(string)
}

variable "security_group_ids" {
  description = "Security group IDs for mount targets"
  type        = list(string)
}