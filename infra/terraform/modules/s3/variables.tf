variable "environment" {
  description = "Environment name"
  type        = string
}

variable "raw_bucket_name" {
  description = "Name for raw documents bucket"
  type        = string
}

variable "parsed_bucket_name" {
  description = "Name for parsed documents bucket"
  type        = string
}

variable "versioning_enabled" {
  description = "Enable S3 versioning"
  type        = bool
  default     = true
}

variable "encryption_enabled" {
  description = "Enable S3 encryption"
  type        = bool
  default     = true
}

variable "cloudfront_oai_id" {
  description = "CloudFront Origin Access Identity ID (optional)"
  type        = string
  default     = ""
}