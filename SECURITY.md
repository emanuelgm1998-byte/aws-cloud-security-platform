# Security and operational boundaries

Do not submit credentials, customer findings or exploit details in public issues. Contact the repository owner through the linked professional profile for coordinated reporting.

This release has no authorized live AWS execution. Credential-free mock validation does not prove IAM integration, event delivery, Cognito login or recovery in a real account. Local loopback serving is for a trusted workstation only. Caller-supplied local actor names cannot enforce real separation of duties.

Threats addressed in code include cross-scope queries, stale updates, repeat events, unsafe exports, expired approvals and resource drift. Cloud readers have no mutation API. The worker has only table write/read, queue and logging permissions. Source events remain a trust boundary: only authorized event publishers may deliver findings.

Before production, independently review service ownership, event source provenance, account enrollment, API authorization, provider policies, retention, recovery and scanner findings. Test dead-letter replay with idempotency, Cognito MFA, browser PKCE, KMS integration and restoration in an isolated authorized account. Establish alarm subscriptions; a provisioned SNS topic alone does not notify a human.

CloudFront default certificates, broad regional CSP endpoint patterns, optional DynamoDB PITR and the lack of WAF are explicit defaults requiring environment review. The product does not claim regulatory certification.
