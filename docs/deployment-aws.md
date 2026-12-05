# AWS Deployment Guide

## Prerequisites

- AWS Account with appropriate permissions
- AWS CLI configured with credentials
- Terraform 1.5+
- Docker for building images
- Domain name with ACM certificate (for HTTPS)
- GitHub repository for CI/CD

## Architecture Overview

The AWS deployment uses:
- **VPC**: Public/private/database subnets across 2 AZs
- **ECS Fargate**: API, Web, Worker services
- **RDS PostgreSQL**: Multi-AZ for production
- **S3**: Raw and parsed document storage
- **SQS**: Ingest queue with DLQ
- **Qdrant on ECS + EFS**: Vector database with persistence
- **ALB**: HTTPS termination, WAF, path-based routing
- **ECR**: Container image registry
- **CloudWatch**: Logs and metrics

## Setup Steps

### 1. Prepare AWS Resources

```bash
# Create S3 bucket for Terraform state
aws s3 mb s3://mmrag-terraform-state --region us-east-1
aws s3api put-bucket-versioning --bucket mmrag-terraform-state --versioning-configuration Status=Enabled

# Create DynamoDB table for state locking
aws dynamodb create-table \
  --table-name terraform-locks \
  --attribute-definitions AttributeName=LockID,AttributeType=S \
  --key-schema AttributeName=LockID,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region us-east-1

# Request ACM certificate for your domain
aws acm request-certificate \
  --domain-name mmrag.example.com \
  --subject-alternative-names "*.mmrag.example.com" \
  --validation-method DNS \
  --region us-east-1
```

### 2. Configure Terraform Variables

```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars` with your values:

```hcl
# Required
aws_region = "us-east-1"
environment = "prod"
certificate_arn = "arn:aws:acm:us-east-1:123456789012:certificate/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
allowed_cidrs = ["203.0.113.0/24"]  # Your office IP range

# Database (use strong password!)
db_password = "your-secure-password-here"

# LLM Provider
llm_provider = "groq"
groq_api_key = "gsk_your_key_here"
llm_model = "llama-3.3-70b-versatile"

# Or for Bedrock
llm_provider = "bedrock"
llm_model = "anthropic.claude-3-5-sonnet-20240620-v1:0"
bedrock_model_arns = ["arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-5-sonnet-20240620-v1:0"]

# Embeddings
embed_model = "BAAI/bge-m3"
embed_provider = "local"

# MinerU
mineru_tier = "flash"  # or "standard" for GPU workers
```

### 3. Initialize and Deploy

```bash
# Initialize Terraform
terraform init

# Plan deployment
terraform plan

# Apply (will take 15-20 minutes)
terraform apply
```

### 4. Build and Push Images

```bash
# From project root
./scripts/push-ecr.sh prod v1.0.0
```

### 5. Update ECS Services with New Images

```bash
# Terraform will pick up the new image tags on next apply
terraform apply -var="api_image_tag=v1.0.0" -var="web_image_tag=v1.0.0" -var="worker_image_tag=v1.0.0"
```

Or use the CI/CD pipeline (recommended).

## CI/CD Pipeline Setup

### GitHub Secrets

Add these secrets to your GitHub repository:

| Secret | Description |
|--------|-------------|
| AWS_ACCOUNT_ID | Your 12-digit AWS account ID |
| AWS_REGION | us-east-1 (or your region) |

### IAM Role for GitHub Actions

Create an IAM role `GitHubActionsDeploy` with trust policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::ACCOUNT_ID:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringLike": {
          "token.actions.githubusercontent.com:sub": "repo:ORG/REPO:*"
        }
      }
    }
  ]
}
```

Attach policies:
- `AmazonECS_FullAccess`
- `AmazonEC2ContainerRegistryFullAccess`
- `AmazonS3FullAccess` (for Terraform state)
- `AmazonDynamoDBFullAccess` (for state locking)
- `AWSCloudFormationFullAccess`
- `IAMReadOnlyAccess`

### Deploy via GitHub Actions

```bash
# Push to main → deploys to staging
git push origin main

# Tag a release → deploys to production
git tag v1.0.0
git push origin v1.0.0
```

## Post-Deployment Verification

```bash
# Get ALB DNS name
terraform output alb_dns_name

# Test health endpoints
curl -f https://mmrag.example.com/health
curl -f https://mmrag.example.com/api/v1/health

# Check ECS services
aws ecs describe-services --cluster prod-mmrag --services prod-mmrag-api prod-mmrag-web prod-mmrag-worker --region us-east-1
```

## Scaling Configuration

### API Autoscaling (CPU-based)
```hcl
api_min_count = 2
api_max_count = 6
```

### Web Autoscaling (CPU-based)
```hcl
web_min_count = 2
web_max_count = 4
```

### Worker Autoscaling (Queue-depth based)
```hcl
worker_max_count = 10
# Scales based on SQS queue depth (target: 10 messages per worker)
```

### Manual Scaling

```bash
# Scale API
aws ecs update-service --cluster prod-mmrag --service prod-mmrag-api --desired-count 4 --region us-east-1

# Scale Worker
aws ecs update-service --cluster prod-mmrag --service prod-mmrag-worker --desired-count 5 --region us-east-1
```

## Monitoring

### CloudWatch Dashboards

Key metrics to monitor:
- ECS Service CPU/Memory utilization
- SQS Queue depth (ApproximateNumberOfMessagesVisible)
- RDS CPU/Connections/FreeStorageSpace
- ALB RequestCount/TargetResponseTime/HTTPCode_Target_5XX_Count
- Qdrant search latency

### Logs

```bash
# View API logs
aws logs tail /aws/ecs/prod-mmrag --follow --filter-pattern "api" --region us-east-1

# View Worker logs
aws logs tail /aws/ecs/prod-mmrag --follow --filter-pattern "worker" --region us-east-1
```

### Alerts

Create CloudWatch alarms for:
- API CPU > 80% for 5 minutes
- Worker queue depth > 100 for 5 minutes
- RDS CPU > 80% for 5 minutes
- ALB 5XX errors > 1% for 5 minutes
- SQS DLQ messages > 0

## Backup and Disaster Recovery

### Database Backups

RDS automated backups (configured via `backup_retention_period`):
- Daily snapshots
- Point-in-time recovery
- Cross-region replica (optional)

```bash
# Manual snapshot
aws rds create-db-snapshot \
  --db-instance-identifier prod-mmrag-db \
  --db-snapshot-identifier prod-mmrag-db-manual-$(date +%Y%m%d) \
  --region us-east-1
```

### EFS Backups

AWS Backup for EFS:
```bash
# Create backup plan
aws backup create-backup-plan --backup-plan file://backup-plan.json
```

### S3 Versioning

Enabled by default on both buckets for document recovery.

## Security Hardening

### Network
- Private subnets for all compute
- NAT Gateway for outbound internet
- Security groups with least privilege
- VPC Flow Logs enabled

### Access Control
- ALB CIDR allowlist
- WAF with AWS managed rules
- IAM roles with least privilege
- Secrets in AWS Secrets Manager

### Encryption
- RDS: Encrypted at rest (KMS)
- S3: SSE-S3 encryption
- EFS: Encrypted at rest
- ECR: Encrypted images
- ALB: TLS 1.2+ only

### Compliance
- CloudTrail for API logging
- Config for resource compliance
- GuardDuty for threat detection

## Cost Optimization

### Right-Sizing
- Start with smaller instances, scale up based on metrics
- Use Fargate Spot for worker (up to 70% savings)
- RDS: Use instance class appropriate for workload

### Savings Plans
- Compute Savings Plans for consistent workloads
- ECS Fargate Spot for worker tasks

### Cleanup
```bash
# Destroy staging environment
terraform workspace select staging
terraform destroy

# Destroy production (CAREFUL!)
terraform workspace select production
terraform destroy
```

## Troubleshooting

### Service Not Starting

```bash
# Check service events
aws ecs describe-services --cluster prod-mmrag --services prod-mmrag-api --region us-east-1

# Check task logs
aws logs tail /aws/ecs/prod-mmrag --follow --filter-pattern "ERROR" --region us-east-1
```

### Database Connection Issues

```bash
# Verify security groups
aws ec2 describe-security-groups --group-ids sg-xxxxxxxx --region us-east-1

# Test connectivity from ECS task
aws ecs execute-command --cluster prod-mmrag --task TASK_ID --container api --command "psql \$DATABASE_URL -c 'SELECT 1'" --interactive --region us-east-1
```

### Qdrant Not Accessible

```bash
# Check service discovery
aws servicediscovery discover-instances --namespace-name prod.internal --service-name qdrant --region us-east-1

# Check EFS mount
aws efs describe-mount-targets --file-system-id fs-xxxxxxxx --region us-east-1
```

### Image Pull Errors

```bash
# Verify ECR permissions
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com

# Check image exists
aws ecr describe-images --repository-name prod-mmrag-api --region us-east-1
```

## Upgrades

### Terraform Version
```bash
terraform version
# Upgrade if needed
brew upgrade terraform
```

### Provider Versions
Check `versions.tf` and update as needed.

### Application Updates
1. Build new images with updated code
2. Push to ECR with new tag
3. Update Terraform variables
4. Apply changes

```bash
./scripts/push-ecr.sh prod v1.1.0
terraform apply -var="api_image_tag=v1.1.0" -var="web_image_tag=v1.1.0" -var="worker_image_tag=v1.1.0"
```

## Rollback

```bash
# Quick rollback to previous image
terraform apply -var="api_image_tag=v1.0.0" -var="web_image_tag=v1.0.0" -var="worker_image_tag=v1.0.0"

# Or use ECS deployment rollback
aws ecs update-service --cluster prod-mmrag --service prod-mmrag-api --task-definition prod-mmrag-api:PREVIOUS_REVISION --region us-east-1
```