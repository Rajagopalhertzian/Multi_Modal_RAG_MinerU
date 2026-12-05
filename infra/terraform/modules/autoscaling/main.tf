# SQS Queue for scaling metric
data "aws_sqs_queue" "main" {
  queue_url = var.sqs_queue_url
}

# CloudWatch Metric for queue depth
resource "aws_cloudwatch_metric_alarm" "scale_up" {
  alarm_name          = "${var.environment}-mmrag-worker-scale-up"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "ApproximateNumberOfMessagesVisible"
  namespace           = "AWS/SQS"
  period              = 60
  statistic           = "Average"
  threshold           = var.target_queue_depth
  alarm_description   = "Scale up worker when queue depth exceeds target"
  alarm_actions       = [aws_appautoscaling_policy.scale_up.arn]

  dimensions = {
    QueueName = data.aws_sqs_queue.main.name
  }

  tags = {
    Environment = var.environment
    Component   = "worker-autoscaling"
  }
}

resource "aws_cloudwatch_metric_alarm" "scale_down" {
  alarm_name          = "${var.environment}-mmrag-worker-scale-down"
  comparison_operator = "LessThanThreshold"
  evaluation_periods  = 5
  metric_name         = "ApproximateNumberOfMessagesVisible"
  namespace           = "AWS/SQS"
  period              = 60
  statistic           = "Average"
  threshold           = var.target_queue_depth / 2
  alarm_description   = "Scale down worker when queue depth is below half target"
  alarm_actions       = [aws_appautoscaling_policy.scale_down.arn]

  dimensions = {
    QueueName = data.aws_sqs_queue.main.name
  }

  tags = {
    Environment = var.environment
    Component   = "worker-autoscaling"
  }
}

# Application Autoscaling Target
resource "aws_appautoscaling_target" "worker" {
  max_capacity       = var.max_capacity
  min_capacity       = var.min_capacity
  resource_id        = "service/${var.cluster_name}/${var.service_name}"
  scalable_dimension = "ecs:service:DesiredCount"
  service_namespace  = "ecs"
}

# Scale Up Policy
resource "aws_appautoscaling_policy" "scale_up" {
  name               = "${var.environment}-mmrag-worker-scale-up"
  policy_type        = "StepScaling"
  resource_id        = aws_appautoscaling_target.worker.resource_id
  scalable_dimension = aws_appautoscaling_target.worker.scalable_dimension
  service_namespace  = aws_appautoscaling_target.worker.service_namespace

  step_scaling_policy_configuration {
    adjustment_type         = "ChangeInCapacity"
    cooldown                = 60
    metric_aggregation_type = "Average"

    step_adjustment {
      metric_interval_lower_bound = 0
      scaling_adjustment          = 2
    }
  }
}

# Scale Down Policy
resource "aws_appautoscaling_policy" "scale_down" {
  name               = "${var.environment}-mmrag-worker-scale-down"
  policy_type        = "StepScaling"
  resource_id        = aws_appautoscaling_target.worker.resource_id
  scalable_dimension = aws_appautoscaling_target.worker.scalable_dimension
  service_namespace  = aws_appautoscaling_target.worker.service_namespace

  step_scaling_policy_configuration {
    adjustment_type         = "ChangeInCapacity"
    cooldown                = 300
    metric_aggregation_type = "Average"

    step_adjustment {
      metric_interval_upper_bound = 0
      scaling_adjustment          = -1
    }
  }
}

# Scheduled scaling for predictable workloads (optional)
resource "aws_appautoscaling_scheduled_action" "scale_down_night" {
  count = var.scheduled_scaling_enabled ? 1 : 0

  name                    = "${var.environment}-mmrag-worker-scale-down-night"
  resource_id             = aws_appautoscaling_target.worker.resource_id
  scalable_dimension      = aws_appautoscaling_target.worker.scalable_dimension
  service_namespace       = aws_appautoscaling_target.worker.service_namespace
  schedule                = "cron(0 2 * * ? *)" # 2 AM UTC
  scalable_target_action {
    min_capacity = 0
    max_capacity = var.max_capacity
  }
}

resource "aws_appautoscaling_scheduled_action" "scale_up_morning" {
  count = var.scheduled_scaling_enabled ? 1 : 0

  name                    = "${var.environment}-mmrag-worker-scale-up-morning"
  resource_id             = aws_appautoscaling_target.worker.resource_id
  scalable_dimension      = aws_appautoscaling_target.worker.scalable_dimension
  service_namespace       = aws_appautoscaling_target.worker.service_namespace
  schedule                = "cron(0 8 * * ? *)" # 8 AM UTC
  scalable_target_action {
    min_capacity = 1
    max_capacity = var.max_capacity
  }
}

output "autoscaling_target_arn" {
  value = aws_appautoscaling_target.worker.arn
}