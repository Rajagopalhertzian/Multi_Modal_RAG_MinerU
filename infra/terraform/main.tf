terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
    tls = {
      source  = "hashicorp/tls"
      version = "~> 4.0"
    }
  }

  backend "s3" {
    bucket         = "mmrag-terraform-state"
    key            = "prod/terraform.tfstate"
    region         = "us-east-1"
    encrypt        = true
    dynamodb_table = "terraform-locks"
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "mmrag"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}

# VPC Module
module "vpc" {
  source = "./modules/vpc"

  vpc_cidr           = var.vpc_cidr
  public_subnet_cidrs  = var.public_subnet_cidrs
  private_subnet_cidrs = var.private_subnet_cidrs
  database_subnet_cidrs = var.database_subnet_cidrs
  availability_zones   = var.availability_zones
  environment         = var.environment
  nat_gateway_enabled = var.nat_gateway_enabled
}

# ECR Repositories
module "ecr" {
  source = "./modules/ecr"

  environment = var.environment
  repositories = [
    "api",
    "web",
    "worker"
  ]
}

# RDS Postgres
module "rds" {
  source = "./modules/rds"

  vpc_id             = module.vpc.vpc_id
  database_subnet_ids = module.vpc.database_subnet_ids
  security_group_ids = [module.vpc.database_security_group_id]

  environment     = var.environment
  db_instance_class = var.db_instance_class
  db_allocated_storage = var.db_allocated_storage
  db_username     = var.db_username
  db_password     = var.db_password
  db_name         = var.db_name
  backup_retention_period = var.backup_retention_period
  deletion_protection = var.deletion_protection
  multi_az        = var.multi_az
}

# S3 Buckets
module "s3" {
  source = "./modules/s3"

  environment = var.environment
  raw_bucket_name = "${var.environment}-mmrag-raw"
  parsed_bucket_name = "${var.environment}-mmrag-parsed"
  versioning_enabled = true
  encryption_enabled = true
}

# SQS Queues
module "sqs" {
  source = "./modules/sqs"

  environment = var.environment
  queue_name = "ingest"
  dlq_name = "ingest-dlq"
  visibility_timeout = 3600
  max_receive_count = 3
}

# Qdrant on ECS
module "qdrant" {
  source = "./modules/qdrant"

  vpc_id             = module.vpc.vpc_id
  private_subnet_ids = module.vpc.private_subnet_ids
  security_group_ids = [module.vpc.qdrant_security_group_id]

  environment = var.environment
  efs_file_system_id = module.efs.efs_file_system_id
  efs_access_point_id = module.efs.efs_access_point_id
  cpu = var.qdrant_cpu
  memory = var.qdrant_memory
  replica_count = var.qdrant_replica_count
}

# EFS for Qdrant persistence
module "efs" {
  source = "./modules/efs"

  vpc_id             = module.vpc.vpc_id
  private_subnet_ids = module.vpc.private_subnet_ids
  security_group_ids = [module.vpc.efs_security_group_id]

  environment = var.environment
}

# ALB
module "alb" {
  source = "./modules/alb"

  vpc_id             = module.vpc.vpc_id
  public_subnet_ids  = module.vpc.public_subnet_ids
  security_group_ids = [module.vpc.alb_security_group_id]

  environment = var.environment
  certificate_arn = var.certificate_arn
  allowed_cidrs = var.allowed_cidrs
  target_group_api_arn = module.ecs.api_target_group_arn
  target_group_web_arn = module.ecs.web_target_group_arn
}

# ECS Services
module "ecs" {
  source = "./modules/ecs"

  vpc_id             = module.vpc.vpc_id
  private_subnet_ids = module.vpc.private_subnet_ids
  security_group_ids = [module.vpc.ecs_security_group_id]

  environment = var.environment

  # API service
  api_image_uri = "${module.ecr.api_repository_url}:latest"
  api_cpu = var.api_cpu
  api_memory = var.api_memory
  api_desired_count = var.api_desired_count
  api_min_count = var.api_min_count
  api_max_count = var.api_max_count

  # Web service
  web_image_uri = "${module.ecr.web_repository_url}:latest"
  web_cpu = var.web_cpu
  web_memory = var.web_memory
  web_desired_count = var.web_desired_count
  web_min_count = var.web_min_count
  web_max_count = var.web_max_count

  # Worker service
  worker_image_uri = "${module.ecr.worker_repository_url}:latest"
  worker_cpu = var.worker_cpu
  worker_memory = var.worker_memory
  worker_min_count = 0
  worker_max_count = var.worker_max_count

  # Service configuration
  database_url = "postgresql+asyncpg://${var.db_username}:${var.db_password}@${module.rds.db_endpoint}/${var.db_name}"
  qdrant_url = "http://${module.qdrant.service_discovery_name}:6333"
  sqs_queue_url = module.sqs.queue_url
  sqs_dlq_url = module.sqs.dlq_url
  s3_raw_bucket = module.s3.raw_bucket_name
  s3_parsed_bucket = module.s3.parsed_bucket_name
  aws_region = var.aws_region

  # LLM Configuration
  llm_provider = var.llm_provider
  llm_model = var.llm_model
  groq_api_key = var.groq_api_key
  anthropic_api_key = var.anthropic_api_key
  openai_api_key = var.openai_api_key
  openai_base_url = var.openai_base_url

  # Embedding Configuration
  embed_model = var.embed_model
  embed_provider = var.embed_provider
  cohere_api_key = var.cohere_api_key

  # MinerU Configuration
  mineru_tier = var.mineru_tier

  # Log configuration
  log_group_name = "/aws/ecs/${var.environment}-mmrag"
}

# IAM Roles
module "iam" {
  source = "./modules/iam"

  environment = var.environment
  ecr_repositories = [
    module.ecr.api_repository_arn,
    module.ecr.web_repository_arn,
    module.ecr.worker_repository_arn,
  ]
  s3_buckets = [
    module.s3.raw_bucket_arn,
    module.s3.parsed_bucket_arn,
  ]
  sqs_queues = [
    module.sqs.queue_arn,
    module.sqs.dlq_arn,
  ]
  secrets_manager_arns = var.secrets_manager_arns
  bedrock_model_arns = var.bedrock_model_arns
}

# Autoscaling for Worker
module "autoscaling" {
  source = "./modules/autoscaling"

  environment = var.environment
  cluster_name = module.ecs.cluster_name
  service_name = module.ecs.worker_service_name
  sqs_queue_url = module.sqs.queue_url
  min_capacity = 0
  max_capacity = var.worker_max_count
  target_queue_depth = 10
}