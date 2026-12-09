locals {
  name = "${var.name}-${var.environment}"
  tags = { Product = "aws-cloud-security-platform", Environment = var.environment, ManagedBy = "Terraform" }
}
