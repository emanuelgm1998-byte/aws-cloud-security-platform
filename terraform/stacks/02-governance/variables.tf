variable "name" {
  type    = string
  default = "cloud-security"
}

variable "account_id" {
  type = string
}

variable "region" {
  type    = string
  default = "us-east-1"
}

variable "environment" {
  type    = string
  default = "development"
}

variable "kms_key_arn" {
  type = string
}

variable "manage_config" {
  type    = bool
  default = false
}

variable "manage_cloudtrail" {
  type    = bool
  default = false
}

variable "organization_trail" {
  type    = bool
  default = false
}
