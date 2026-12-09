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

variable "manage_securityhub" {
  type    = bool
  default = false
}

variable "manage_guardduty" {
  type    = bool
  default = false
}

variable "manage_inspector" {
  type    = bool
  default = false
}

variable "manage_access_analyzer" {
  type    = bool
  default = false
}

variable "manage_macie" {
  type    = bool
  default = false
}

variable "standards_arns" {
  type    = set(string)
  default = []
}

variable "inspector_types" {
  type    = set(string)
  default = ["ECR"]
}

variable "guardduty_features" {
  type    = set(string)
  default = []
}

variable "analyzer_type" {
  type    = string
  default = "ACCOUNT"
}

variable "linked_regions" {
  type    = list(string)
  default = []
}
