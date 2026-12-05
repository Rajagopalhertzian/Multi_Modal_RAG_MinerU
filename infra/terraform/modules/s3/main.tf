# Raw bucket
resource "aws_s3_bucket" "raw" {
  bucket = var.raw_bucket_name

  server_side_encryption_configuration {
    rule {
      apply_server_side_encryption_by_default {
        sse_algorithm = "AES256"
      }
    }
  }

  versioning {
    enabled = var.versioning_enabled
  }

  lifecycle_rule {
    enabled = true
    transition {
      days          = 30
      storage_class = "STANDARD_IA"
    }
    transition {
      days          = 90
      storage_class = "GLACIER"
    }
    expiration {
      days = 365
    }
  }

  cors_rule {
    allowed_headers = ["*"]
    allowed_methods = ["GET", "PUT", "POST", "HEAD"]
    allowed_origins = ["*"]
    max_age         = 3600
  }

  tags = {
    Name        = "${var.environment}-mmrag-raw"
    Environment = var.environment
    Purpose     = "raw-documents"
  }
}

# Parsed bucket
resource "aws_s3_bucket" "parsed" {
  bucket = var.parsed_bucket_name

  server_side_encryption_configuration {
    rule {
      apply_server_side_encryption_by_default {
        sse_algorithm = "AES256"
      }
    }
  }

  versioning {
    enabled = var.versioning_enabled
  }

  lifecycle_rule {
    enabled = true
    transition {
      days          = 30
      storage_class = "STANDARD_IA"
    }
    transition {
      days          = 90
      storage_class = "GLACIER"
    }
  }

  cors_rule {
    allowed_headers = ["*"]
    allowed_methods = ["GET", "PUT", "POST", "HEAD"]
    allowed_origins = ["*"]
    max_age         = 3600
  }

  tags = {
    Name        = "${var.environment}-mmrag-parsed"
    Environment = var.environment
    Purpose     = "parsed-documents"
  }
}

# Bucket policies for public read (if needed)
resource "aws_s3_bucket_policy" "raw" {
  bucket = aws_s3_bucket.raw.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "AllowReadFromCloudFront"
        Effect = "Allow"
        Principal = {
          CanonicalUser = var.cloudfront_oai_id != "" ? var.cloudfront_oai_id : "*"
        }
        Action   = "s3:GetObject"
        Resource = "${aws_s3_bucket.raw.arn}/*"
        Condition = {
          StringEquals = {
            "aws:Referer" = "https://${var.environment}.mmrag.example.com"
          }
        }
      }
    ]
  })
}

resource "aws_s3_bucket_public_access_block" "raw" {
  bucket = aws_s3_bucket.raw.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_public_access_block" "parsed" {
  bucket = aws_s3_bucket.parsed.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

output "raw_bucket_name" {
  value = aws_s3_bucket.raw.bucket
}

output "raw_bucket_arn" {
  value = aws_s3_bucket.raw.arn
}

output "parsed_bucket_name" {
  value = aws_s3_bucket.parsed.bucket
}

output "parsed_bucket_arn" {
  value = aws_s3_bucket.parsed.arn
}