# Architecture V3

## Stack contracts

| Stack | Owns | Required inputs |
| --- | --- | --- |
| 00-bootstrap | State bucket and state key | Account, region, naming |
| 01-foundation | Platform key, optional delivery roles and budget | Existing OIDC provider and reviewed policies when roles enabled |
| 02-governance | Owned Config recorder, trail and audit archive | Foundation key, ownership decisions |
| 03-detection | Selected owned detection services | Account, region, standards and scan types |
| 05-reporting | Findings table, reports bucket, Cognito, API, frontend delivery | Foundation key, built Lambda archive, allowed accounts |
| 04-automation | Event routing, queues, worker and alarms | Reporting table/ARN/topic, foundation key, Lambda archive |

Generated tfvars contain profile inputs. Supply the cross-stack outputs explicitly before any future deployment. The generator is not an apply orchestrator. Bootstrap starts with local state; an authorized operator must review state migration and S3 locking. Do not keep two active state owners.

## Ownership and service coverage

Managed services may be created; existing and external services remain outside Terraform ownership. A supplied reference is a prerequisite assertion, not a live discovery result. Never import or disable a service automatically. The generator selects the first region for the multi-region CloudTrail. Config global-resource recording currently assumes us-east-1; installations without that region need explicit coverage design.

CSPM alone requires Config coverage. An existing service-linked recorder must not be duplicated. Standards ARN lists are empty by default, so operators must explicitly select standards before expecting control evaluation. GuardDuty additional features and Macie default off; Inspector types are selected explicitly. Enterprise organization enrollment, delegated administration and policy attachment remain buyer-owned procedures.

## Data and identity

Partition keys combine dataset, account and region. Sort keys contain the normalized finding identity. DynamoDB stores JSON bodies with optimistic revisions; SQLite provides the local adapter. Raw source evidence is retained in the record, but excluded from list responses. Envelopes are bounded to 240 KB. Identical timestamps with conflicting payloads are rejected for reconciliation; do not enable duplicate direct and aggregated sources without checking their representations.

Queries return at most 100 examined records and apply optional filters afterward. An empty page can have a continuation token. Cursors bind scope and filters but are not encrypted. Exports cap at 10,000 findings.

Cognito authorization code with PKCE protects the cloud console. API Gateway validates JWTs and scopes; the read handler checks issuer, client, expiry, token use and security groups. Readers, reviewers and admins share configured fleet visibility. The Lambda artifact excludes local fixtures and remediation execution.

## Scoring

Risk = 40% severity + 25% exposure + 20% criticality + 15% sensitivity. Each context factor records verified, inferred or unknown provenance. Unknown factors contribute a lower/upper interval; priority uses the upper bound. Thresholds are 80 critical, 60 high and 35 medium.

Posture = passed / evaluated controls. Coverage = evaluated / applicable controls. Unknown and stale results are excluded from evaluated controls, not treated as passes. Suppressed failures remain failures. Scores are internal methodology, not AWS native security scores or compliance certification.

## Current integration boundaries

The reports bucket is provisioned storage; automatic report upload and raw S3 archival pipelines are not implemented. Cloud control inventory, historical trends, organization discovery, real exception workflows and cloud remediation are pending. The local exception library models expiry and independent review. Remediation is exclusively a synthetic transactional simulator.

## Official references

- [CSPM prerequisites](https://docs.aws.amazon.com/securityhub/latest/userguide/securityhub-setup-prereqs.html)
- [CSPM findings and ASFF](https://docs.aws.amazon.com/securityhub/latest/userguide/securityhub-findings.html)
- [Security Hub OCSF](https://docs.aws.amazon.com/securityhub/latest/userguide/securityhub-ocsf.html)
- [Organization configuration transition](https://docs.aws.amazon.com/securityhub/latest/userguide/central-configuration-intro.html)
- [Inspector scanning coverage](https://docs.aws.amazon.com/inspector/latest/user/scanning-resources.html)

Service support and organization configuration must be rechecked against current AWS documentation before deployment.
