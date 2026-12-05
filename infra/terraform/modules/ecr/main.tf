resource "aws_ecr_repository" "repositories" {
  for_each = toset(var.repositories)

  name                 = "${var.environment}-mmrag-${each.key}"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  encryption_configuration {
    encryption_type = "AES256"
  }

  lifecycle_policy {
    policy = jsonencode({
      rules = [
        {
          rulePriority = 1
          description  = "Keep last 10 images"
          selection = {
            tagStatus     = "any"
            countType     = "imageCountMoreThan"
            countNumber   = 10
          }
          action = {
            type = "expire"
          }
        }
      ]
    })
  }

  tags = {
    Environment = var.environment
    Component   = each.key
  }
}

resource "aws_ecr_lifecycle_policy" "repositories" {
  for_each = aws_ecr_repository.repositories

  repository = each.value.name
  policy     = each.value.lifecycle_policy[0].policy
}

output "repository_urls" {
  description = "Map of repository names to URLs"
  value = {
    for k, v in aws_ecr_repository.repositories : k => v.repository_url
  }
}

output "repository_arns" {
  description = "Map of repository names to ARNs"
  value = {
    for k, v in aws_ecr_repository.repositories : k => v.arn
  }
}

# Convenience outputs for each repository
output "api_repository_url" {
  value = aws_ecr_repository.repositories["api"].repository_url
}

output "api_repository_arn" {
  value = aws_ecr_repository.repositories["api"].arn
}

output "web_repository_url" {
  value = aws_ecr_repository.repositories["web"].repository_url
}

output "web_repository_arn" {
  value = aws_ecr_repository.repositories["web"].arn
}

output "worker_repository_url" {
  value = aws_ecr_repository.repositories["worker"].repository_url
}

output "worker_repository_arn" {
  value = aws_ecr_repository.repositories["worker"].arn
}