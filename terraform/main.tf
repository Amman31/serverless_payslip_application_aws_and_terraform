terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  backend "s3" {
    bucket = "terraform_tf_state"
    region = "eu-north-1"
    key    = "terraform.tfstate"
    dynamodb_table = "terraform-tf-lock-table"
  }
}

# Configure the AWS Provider
provider "aws" {
  region = "eu-north-1"
}
