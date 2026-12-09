# Cost methodology

No AWS resources were created during engineering. Installation uses public dependency downloads. No verified monthly dollar estimate is claimed.

Budget an account-region matrix: Config configuration items and rule evaluations, CSPM checks, GuardDuty analyzed events and optional protections, Inspector scan resources, Access Analyzer analysis types, optional Macie discovery, CloudTrail storage and events, KMS requests/keys, Lambda duration, SQS requests, DynamoDB reads/writes, S3 storage, CloudFront delivery, Cognito users and CloudWatch logs/alarms.

Starter disables GuardDuty, Inspector and Macie in the supplied profile. Professional enables GuardDuty and Inspector. Enterprise starts with the same detection defaults; additional accounts and regions multiply coverage and cost. Existing organization services must be inventoried to prevent duplicate charging. AWS Budgets alerts do not enforce spending caps.

Capture current regional prices and expected usage in the buyer's AWS Pricing Calculator before activation. Include retention, burst traffic, optional protection plans and cross-region costs. Final cost approval and ongoing budget ownership belong to the buyer.
