terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  # Remote state (S3) is configured per environment at init time by the deploy workflow, e.g.
  #   terraform init -backend-config=backend.hcl
  backend "s3" {}
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      app         = var.app_name
      environment = var.environment
      managed_by  = "terraform"
    }
  }
}
