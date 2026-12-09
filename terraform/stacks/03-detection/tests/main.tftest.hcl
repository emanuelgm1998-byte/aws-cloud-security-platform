mock_provider "aws" {}
variables {
  account_id             = "000000000000"
  region                 = "us-east-1"
  manage_securityhub     = true
  manage_guardduty       = true
  manage_inspector       = true
  manage_access_analyzer = true
  manage_macie           = true
}
run "mock_plan" {
  command = plan
}
