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

variable "oidc_provider_arn" {
  type    = string
  default = null
}

variable "oidc_subjects" {
  type    = map(string)
  default = {}
}

variable "role_policy_json" {
  type    = map(string)
  default = {}
}

variable "enable_budget" {
  type    = bool
  default = false
}

variable "budget_usd" {
  type    = number
  default = 100
}

variable "budget_emails" {
  type    = list(string)
  default = []
}
