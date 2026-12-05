terraform {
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

# Additional provider for us-east-1 (for ACM certificates, CloudFront, etc.)
provider "aws" {
  alias  = "us_east_1"
  region = "us-east-1"
}

# Random provider for generating unique names
provider "random" {}

# TLS provider for generating self-signed certs (dev only)
provider "tls" {}