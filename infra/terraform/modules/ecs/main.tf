# CloudWatch Log Group
resource "aws_cloudwatch_log_group" "main" {
  name              = var.log_group_name
  retention_in_days = 30

  tags = {
    Environment = var.environment
  }
}

# ECS Cluster
resource "aws_ecs_cluster" "main" {
  name = "${var.environment}-mmrag"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }

  configuration {
    execute_command_configuration {
      logging = "OVERRIDE"

      log_configuration {
        cloud_watch_log_group_name = var.log_group_name
      }
    }
  }

  tags = {
    Environment = var.environment
  }
}

# Service Discovery Namespace
resource "aws_service_discovery_private_dns_namespace" "main" {
  name        = "${var.environment}.internal"
  vpc         = var.vpc_id
  description = "Service discovery for ${var.environment} environment"
}

# API Task Definition
resource "aws_ecs_task_definition" "api" {
  family                   = "${var.environment}-mmrag-api"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = var.api_cpu
  memory                   = var.api_memory
  execution_role_arn       = var.execution_role_arn
  task_role_arn            = var.api_task_role_arn

  container_definitions = jsonencode([
    {
      name      = "api"
      image     = var.api_image_uri
      cpu       = var.api_cpu
      memory    = var.api_memory
      essential = true

      portMappings = [
        { containerPort = 8000, protocol = "tcp" }
      ]

      environment = [
        { name = "DATABASE_URL", value = var.database_url },
        { name = "QDRANT_URL", value = var.qdrant_url },
        { name = "SQS_QUEUE_URL", value = var.sqs_queue_url },
        { name = "SQS_DLQ_URL", value = var.sqs_dlq_url },
        { name = "S3_BUCKET_RAW", value = var.s3_raw_bucket },
        { name = "S3_BUCKET_PARSED", value = var.s3_parsed_bucket },
        { name = "AWS_REGION", value = var.aws_region },
        { name = "LLM_PROVIDER", value = var.llm_provider },
        { name = "LLM_MODEL", value = var.llm_model },
        { name = "GROQ_API_KEY", value = var.groq_api_key },
        { name = "ANTHROPIC_API_KEY", value = var.anthropic_api_key },
        { name = "OPENAI_API_KEY", value = var.openai_api_key },
        { name = "OPENAI_BASE_URL", value = var.openai_base_url },
        { name = "EMBED_MODEL", value = var.embed_model },
        { name = "EMBED_PROVIDER", value = var.embed_provider },
        { name = "COHERE_API_KEY", value = var.cohere_api_key },
        { name = "MINERU_TIER", value = var.mineru_tier },
        { name = "MINERU_HOME", value = "/models" },
        { name = "API_HOST", value = "0.0.0.0" },
        { name = "API_PORT", value = "8000" },
        { name = "LOG_LEVEL", value = "INFO" },
        { name = "ALLOWED_CIDRS", value = join(",", var.allowed_cidrs) }
      ]

      secrets = [
        { name = "DATABASE_URL", valueFrom = var.database_url_secret_arn }
      ]

      mountPoints = [
        { sourceVolume = "models", containerPath = "/models", readOnly = true }
      ]

      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = var.log_group_name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "api"
        }
      }

      healthCheck = {
        command  = ["CMD-SHELL", "curl -f http://localhost:8000/health || exit 1"]
        interval = 30
        timeout  = 10
        retries  = 3
        startPeriod = 60
      }

      ulimits = [
        { name = "nofile", softLimit = 65536, hardLimit = 65536 }
      ]
    }
  ])

  volume {
    name = "models"

    efs_volume_configuration {
      file_system_id          = var.models_efs_file_system_id
      transit_encryption      = "ENABLED"
      authorization_config {
        access_point_id = var.models_efs_access_point_id
        iam             = "ENABLED"
      }
    }
  }

  tags = {
    Environment = var.environment
    Component   = "api"
  }
}

# Web Task Definition
resource "aws_ecs_task_definition" "web" {
  family                   = "${var.environment}-mmrag-web"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = var.web_cpu
  memory                   = var.web_memory
  execution_role_arn       = var.execution_role_arn
  task_role_arn            = var.web_task_role_arn

  container_definitions = jsonencode([
    {
      name      = "web"
      image     = var.web_image_uri
      cpu       = var.web_cpu
      memory    = var.web_memory
      essential = true

      portMappings = [
        { containerPort = 80, protocol = "tcp" }
      ]

      environment = [
        { name = "API_URL", value = "https://${var.environment}.mmrag.example.com/api" }
      ]

      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = var.log_group_name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "web"
        }
      }

      healthCheck = {
        command  = ["CMD-SHELL", "curl -f http://localhost/health || exit 1"]
        interval = 30
        timeout  = 10
        retries  = 3
        startPeriod = 30
      }
    }
  ])

  tags = {
    Environment = var.environment
    Component   = "web"
  }
}

# Worker Task Definition
resource "aws_ecs_task_definition" "worker" {
  family                   = "${var.environment}-mmrag-worker"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = var.worker_cpu
  memory                   = var.worker_memory
  execution_role_arn       = var.execution_role_arn
  task_role_arn            = var.worker_task_role_arn

  container_definitions = jsonencode([
    {
      name      = "worker"
      image     = var.worker_image_uri
      cpu       = var.worker_cpu
      memory    = var.worker_memory
      essential = true

      environment = [
        { name = "DATABASE_URL", value = var.database_url },
        { name = "QDRANT_URL", value = var.qdrant_url },
        { name = "SQS_QUEUE_URL", value = var.sqs_queue_url },
        { name = "SQS_DLQ_URL", value = var.sqs_dlq_url },
        { name = "S3_BUCKET_RAW", value = var.s3_raw_bucket },
        { name = "S3_BUCKET_PARSED", value = var.s3_parsed_bucket },
        { name = "AWS_REGION", value = var.aws_region },
        { name = "LLM_PROVIDER", value = var.llm_provider },
        { name = "LLM_MODEL", value = var.llm_model },
        { name = "GROQ_API_KEY", value = var.groq_api_key },
        { name = "ANTHROPIC_API_KEY", value = var.anthropic_api_key },
        { name = "OPENAI_API_KEY", value = var.openai_api_key },
        { name = "OPENAI_BASE_URL", value = var.openai_base_url },
        { name = "EMBED_MODEL", value = var.embed_model },
        { name = "EMBED_PROVIDER", value = var.embed_provider },
        { name = "COHERE_API_KEY", value = var.cohere_api_key },
        { name = "MINERU_TIER", value = var.mineru_tier },
        { name = "MINERU_HOME", value = "/models" },
        { name = "LOG_LEVEL", value = "INFO" },
        { name = "WORKER_CONCURRENCY", value = "1" },
        { name = "HEARTBEAT_INTERVAL", value = "30" }
      ]

      secrets = [
        { name = "DATABASE_URL", valueFrom = var.database_url_secret_arn }
      ]

      mountPoints = [
        { sourceVolume = "models", containerPath = "/models", readOnly = true }
      ]

      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = var.log_group_name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "worker"
        }
      }

      ulimits = [
        { name = "nofile", softLimit = 65536, hardLimit = 65536 }
      ]
    }
  ])

  volume {
    name = "models"

    efs_volume_configuration {
      file_system_id          = var.models_efs_file_system_id
      transit_encryption      = "ENABLED"
      authorization_config {
        access_point_id = var.models_efs_access_point_id
        iam             = "ENABLED"
      }
    }
  }

  tags = {
    Environment = var.environment
    Component   = "worker"
  }
}

# API Service
resource "aws_ecs_service" "api" {
  name            = "${var.environment}-mmrag-api"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.api.arn
  desired_count   = var.api_desired_count
  launch_type     = "FARGATE"

  network_configuration {
    subnets         = var.private_subnet_ids
    security_groups = var.security_group_ids
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = var.target_group_api_arn
    container_name   = "api"
    container_port   = 8000
  }

  deployment_controller {
    type = "ECS"
  }

  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  service_registries {
    registry_arn = aws_service_discovery_service.api.arn
    port         = 8000
  }

  tags = {
    Environment = var.environment
    Component   = "api"
  }
}

# Web Service
resource "aws_ecs_service" "web" {
  name            = "${var.environment}-mmrag-web"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.web.arn
  desired_count   = var.web_desired_count
  launch_type     = "FARGATE"

  network_configuration {
    subnets         = var.private_subnet_ids
    security_groups = var.security_group_ids
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = var.target_group_web_arn
    container_name   = "web"
    container_port   = 80
  }

  deployment_controller {
    type = "ECS"
  }

  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  service_registries {
    registry_arn = aws_service_discovery_service.web.arn
    port         = 80
  }

  tags = {
    Environment = var.environment
    Component   = "web"
  }
}

# Worker Service
resource "aws_ecs_service" "worker" {
  name            = "${var.environment}-mmrag-worker"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.worker.arn
  desired_count   = var.worker_min_count
  launch_type     = "FARGATE"

  network_configuration {
    subnets         = var.private_subnet_ids
    security_groups = var.security_group_ids
    assign_public_ip = false
  }

  deployment_controller {
    type = "ECS"
  }

  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  tags = {
    Environment = var.environment
    Component   = "worker"
  }
}

# Service Discovery for API
resource "aws_service_discovery_service" "api" {
  name        = "api"
  namespace_id = aws_service_discovery_private_dns_namespace.main.id

  dns_config {
    namespace_id = aws_service_discovery_private_dns_namespace.main.id
    routing_policy = "MULTIVALUE"
    dns_records = [
      {
        type  = "A"
        ttl   = 60
      }
    ]
  }

  health_check_custom_config {
    failure_threshold = 3
  }
}

# Service Discovery for Web
resource "aws_service_discovery_service" "web" {
  name        = "web"
  namespace_id = aws_service_discovery_private_dns_namespace.main.id

  dns_config {
    namespace_id = aws_service_discovery_private_dns_namespace.main.id
    routing_policy = "MULTIVALUE"
    dns_records = [
      {
        type  = "A"
        ttl   = 60
      }
    ]
  }

  health_check_custom_config {
    failure_threshold = 3
  }
}

# API Autoscaling
resource "aws_appautoscaling_target" "api" {
  max_capacity       = var.api_max_count
  min_capacity       = var.api_min_count
  resource_id        = "service/${aws_ecs_cluster.main.name}/${aws_ecs_service.api.name}"
  scalable_dimension = "ecs:service:DesiredCount"
  service_namespace  = "ecs"
}

resource "aws_appautoscaling_policy" "api_scale_up" {
  name               = "${var.environment}-mmrag-api-scale-up"
  policy_type        = "TargetTrackingScaling"
  resource_id        = aws_appautoscaling_target.api.resource_id
  scalable_dimension = aws_appautoscaling_target.api.scalable_dimension
  service_namespace  = aws_appautoscaling_target.api.service_namespace

  target_tracking_scaling_policy_configuration {
    target_value       = 70.0
    predefined_metric_specification {
      predefined_metric_type = "ECSServiceAverageCPUUtilization"
    }
    scale_out_cooldown  = 60
    scale_in_cooldown   = 300
  }
}

resource "aws_appautoscaling_policy" "api_scale_down" {
  name               = "${var.environment}-mmrag-api-scale-down"
  policy_type        = "TargetTrackingScaling"
  resource_id        = aws_appautoscaling_target.api.resource_id
  scalable_dimension = aws_appautoscaling_target.api.scalable_dimension
  service_namespace  = aws_appautoscaling_target.api.service_namespace

  target_tracking_scaling_policy_configuration {
    target_value       = 70.0
    predefined_metric_specification {
      predefined_metric_type = "ECSServiceAverageMemoryUtilization"
    }
    scale_out_cooldown  = 60
    scale_in_cooldown   = 300
  }
}

# Web Autoscaling
resource "aws_appautoscaling_target" "web" {
  max_capacity       = var.web_max_count
  min_capacity       = var.web_min_count
  resource_id        = "service/${aws_ecs_cluster.main.name}/${aws_ecs_service.web.name}"
  scalable_dimension = "ecs:service:DesiredCount"
  service_namespace  = "ecs"
}

resource "aws_appautoscaling_policy" "web_scale" {
  name               = "${var.environment}-mmrag-web-scale"
  policy_type        = "TargetTrackingScaling"
  resource_id        = aws_appautoscaling_target.web.resource_id
  scalable_dimension = aws_appautoscaling_target.web.scalable_dimension
  service_namespace  = aws_appautoscaling_target.web.service_namespace

  target_tracking_scaling_policy_configuration {
    target_value       = 70.0
    predefined_metric_specification {
      predefined_metric_type = "ECSServiceAverageCPUUtilization"
    }
    scale_out_cooldown  = 60
    scale_in_cooldown   = 300
  }
}

output "cluster_id" {
  value = aws_ecs_cluster.main.id
}

output "cluster_name" {
  value = aws_ecs_cluster.main.name
}

output "namespace_id" {
  value = aws_service_discovery_private_dns_namespace.main.id
}

output "api_service_name" {
  value = aws_ecs_service.api.name
}

output "web_service_name" {
  value = aws_ecs_service.web.name
}

output "worker_service_name" {
  value = aws_ecs_service.worker.name
}

output "api_target_group_arn" {
  value = var.target_group_api_arn
}

output "web_target_group_arn" {
  value = var.target_group_web_arn
}