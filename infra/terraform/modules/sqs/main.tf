# Dead Letter Queue
resource "aws_sqs_queue" "dlq" {
  name                      = "${var.environment}-mmrag-${var.dlq_name}"
  message_retention_seconds = 1209600 # 14 days

  redrive_allow_policy {
    redrive_permission = "byQueue"
    source_queue_arns  = [aws_sqs_queue.main.arn]
  }

  tags = {
    Name        = "${var.environment}-mmrag-${var.dlq_name}"
    Environment = var.environment
    Purpose     = "dead-letter-queue"
  }
}

# Main Queue
resource "aws_sqs_queue" "main" {
  name                      = "${var.environment}-mmrag-${var.queue_name}"
  message_retention_seconds = 1209600 # 14 days
  visibility_timeout_seconds = var.visibility_timeout
  receive_wait_time_seconds = 20

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dlq.arn
    maxReceiveCount     = var.max_receive_count
  })

  tags = {
    Name        = "${var.environment}-mmrag-${var.queue_name}"
    Environment = var.environment
    Purpose     = "ingest-queue"
  }
}

output "queue_url" {
  value = aws_sqs_queue.main.id
}

output "queue_arn" {
  value = aws_sqs_queue.main.arn
}

output "dlq_url" {
  value = aws_sqs_queue.dlq.id
}

output "dlq_arn" {
  value = aws_sqs_queue.dlq.arn
}