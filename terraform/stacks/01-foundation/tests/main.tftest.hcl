mock_provider "aws" {}
variables {
  account_id = "000000000000"
  region     = "us-east-1"
}
run "mock_plan" {
  command = plan
}
