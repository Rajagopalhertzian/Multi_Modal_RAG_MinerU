# EFS File System
resource "aws_efs_file_system" "main" {
  creation_token = "${var.environment}-mmrag-qdrant"

  encrypted = true

  lifecycle_policy {
    transition_to_ia = "AFTER_30_DAYS"
  }

  backup_policy {
    status = "ENABLED"
  }

  tags = {
    Name        = "${var.environment}-mmrag-qdrant-efs"
    Environment = var.environment
    Purpose     = "qdrant-persistence"
  }
}

# EFS Mount Targets
resource "aws_efs_mount_target" "main" {
  count           = length(var.private_subnet_ids)
  file_system_id  = aws_efs_file_system.main.id
  subnet_id       = var.private_subnet_ids[count.index]
  security_groups = var.security_group_ids

  lifecycle {
    create_before_destroy = true
  }
}

# EFS Access Point for Qdrant
resource "aws_efs_access_point" "qdrant" {
  file_system_id = aws_efs_file_system.main.id

  posix_user {
    uid = 1000
    gid = 1000
  }

  root_directory {
    path = "/qdrant"

    creation_info {
      owner_uid = 1000
      owner_gid = 1000
      permissions = "0755"
    }
  }

  tags = {
    Name = "${var.environment}-mmrag-qdrant-ap"
  }
}

output "efs_file_system_id" {
  value = aws_efs_file_system.main.id
}

output "efs_file_system_arn" {
  value = aws_efs_file_system.main.arn
}

output "efs_access_point_id" {
  value = aws_efs_access_point.qdrant.id
}

output "efs_access_point_arn" {
  value = aws_efs_access_point.qdrant.arn
}