# CloudWatch Log Group
resource "aws_cloudwatch_log_group" "qdrant" {
  name              = "/aws/ecs/${var.environment}-mmrag-qdrant"
  retention_in_days = 30

  tags = {
    Environment = var.environment
    Component   = "qdrant"
  }
}

# Task Definition
resource "aws_ecs_task_definition" "qdrant" {
  family                   = "${var.environment}-mmrag-qdrant"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = var.cpu
  memory                   = var.memory
  execution_role_arn       = var.execution_role_arn
  task_role_arn            = var.task_role_arn

  volume {
    name = "qdrant-data"

    efs_volume_configuration {
      file_system_id          = var.efs_file_system_id
      transit_encryption      = "ENABLED"
      authorization_config {
        access_point_id = var.efs_access_point_id
        iam             = "ENABLED"
      }
    }
  }

  container_definitions = jsonencode([
    {
      name      = "qdrant"
      image     = "qdrant/qdrant:v1.8.0"
      cpu       = var.cpu
      memory    = var.memory
      essential = true

      portMappings = [
        { containerPort = 6333, protocol = "tcp" },
        { containerPort = 6334, protocol = "tcp" }
      ]

      mountPoints = [
        { sourceVolume = "qdrant-data", containerPath = "/qdrant/storage", readOnly = false }
      ]

      environment = [
        { name = "QDRANT__SERVICE__HTTP_PORT", value = "6333" },
        { name = "QDRANT__SERVICE__GRPC_PORT", value = "6334" },
        { name = "QDRANT__STORAGE__STORAGE_PATH", value = "/qdrant/storage" },
        { name = "QDRANT__LOG_LEVEL", value = "INFO" }
      ]

      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = "/aws/ecs/${var.environment}-mmrag-qdrant"
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "qdrant"
        }
      }

      healthCheck = {
        command  = ["CMD-SHELL", "curl -f http://localhost:6333/healthz || exit 1"]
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

  tags = {
    Environment = var.environment
    Component   = "qdrant"
  }
}

# Service Discovery
resource "aws_service_discovery_service" "qdrant" {
  name        = "qdrant"
  namespace_id = var.namespace_id

  dns_config {
    namespace_id = var.namespace_id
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

# ECS Service
resource "aws_ecs_service" "qdrant" {
  name            = "${var.environment}-mmrag-qdrant"
  cluster         = var.cluster_id
  task_definition = aws_ecs_task_definition.qdrant.arn
  desired_count   = var.replica_count
  launch_type     = "FARGATE"

  network_configuration {
    subnets         = var.private_subnet_ids
    security_groups = var.security_group_ids
    assign_public_ip = false
  }

  service_registries {
    registry_arn = aws_service_discovery_service.qdrant.arn
    port         = 6333
  }

  deployment_controller {
    type = "ECS"
  }

  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  load_balancer {
    target_group_arn = var.target_group_arn
    container_name   = "qdrant"
    container_port   = 6333
  }

  tags = {
    Environment = var.environment
    Component   = "qdrant"
  }
}

# Target Group for ALB (internal)
resource "aws_lb_target_group" "qdrant" {
  name        = "${var.environment}-mmrag-qdrant-tg"
  port        = 6333
  protocol    = "HTTP"
  vpc_id      = var.vpc_id
  target_type = "ip"

  health_check {
    path                = "/healthz"
    healthy_threshold   = 2
    unhealthy_threshold = 3
    timeout             = 10
    interval            = 30
  }

  tags = {
    Environment = var.environment
    Component   = "qdrant"
  }
}

output "service_discovery_name" {
  value = "${aws_service_discovery_service.qdrant.name}.${data.aws_service_discovery_namespace.main.name}"
}

output "task_definition_arn" {
  value = aws_ecs_task_definition.qdrant.arn
}

output "service_name" {
  value = aws_ecs_service.qdrant.name
}

data "aws_service_discovery_namespace" "main" {
  id = var.namespace_id
}