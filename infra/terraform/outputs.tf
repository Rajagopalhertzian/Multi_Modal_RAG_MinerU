output "vpc_id" {
  description = "VPC ID"
  value       = module.vpc.vpc_id
}

output "public_subnet_ids" {
  description = "Public subnet IDs"
  value       = module.vpc.public_subnet_ids
}

output "private_subnet_ids" {
  description = "Private subnet IDs"
  value       = module.vpc.private_subnet_ids
}

output "database_subnet_ids" {
  description = "Database subnet IDs"
  value       = module.vpc.database_subnet_ids
}

output "alb_dns_name" {
  description = "ALB DNS name"
  value       = module.alb.alb_dns_name
}

output "alb_arn" {
  description = "ALB ARN"
  value       = module.alb.alb_arn
}

output "api_service_url" {
  description = "API service URL"
  value       = "https://${module.alb.alb_dns_name}/api"
}

output "web_url" {
  description = "Web application URL"
  value       = "https://${module.alb.alb_dns_name}"
}

output "database_endpoint" {
  description = "RDS database endpoint"
  value       = module.rds.db_endpoint
}

output "database_port" {
  description = "RDS database port"
  value       = module.rds.db_port
}

output "raw_bucket_name" {
  description = "S3 raw bucket name"
  value       = module.s3.raw_bucket_name
}

output "parsed_bucket_name" {
  description = "S3 parsed bucket name"
  value       = module.s3.parsed_bucket_name
}

output "sqs_queue_url" {
  description = "SQS queue URL"
  value       = module.sqs.queue_url
}

output "sqs_dlq_url" {
  description = "SQS DLQ URL"
  value       = module.sqs.dlq_url
}

output "qdrant_url" {
  description = "Qdrant service URL (internal)"
  value       = "http://${module.qdrant.service_discovery_name}:6333"
}

output "ecr_api_repository_url" {
  description = "ECR API repository URL"
  value       = module.ecr.api_repository_url
}

output "ecr_web_repository_url" {
  description = "ECR Web repository URL"
  value       = module.ecr.web_repository_url
}

output "ecr_worker_repository_url" {
  description = "ECR Worker repository URL"
  value       = module.ecr.worker_repository_url
}

output "ecs_cluster_name" {
  description = "ECS cluster name"
  value       = module.ecs.cluster_name
}

output "ecs_api_service_name" {
  description = "ECS API service name"
  value       = module.ecs.api_service_name
}

output "ecs_web_service_name" {
  description = "ECS Web service name"
  value       = module.ecs.web_service_name
}

output "ecs_worker_service_name" {
  description = "ECS Worker service name"
  value       = module.ecs.worker_service_name
}

output "api_task_role_arn" {
  description = "API task role ARN"
  value       = module.iam.api_task_role_arn
}

output "web_task_role_arn" {
  description = "Web task role ARN"
  value       = module.iam.web_task_role_arn
}

output "worker_task_role_arn" {
  description = "Worker task role ARN"
  value       = module.iam.worker_task_role_arn
}

output "execution_role_arn" {
  description = "ECS execution role ARN"
  value       = module.iam.execution_role_arn
}