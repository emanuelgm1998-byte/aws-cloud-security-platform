![AWS Cloud Security & CSPM](assets/banner.svg)

# AWS Cloud Security & CSPM Platform

**Detect. Protect. Govern. Remediate.**

Engineering edition 1.0.0 · Architecture V3 · Series 05/07 · [Español](README.es.md)

An inspectable AWS security platform with modular Terraform, a Python findings engine and a React security console. Normalize findings, inspect risk context, measure control coverage and review remediation proposals in a reproducible local workspace.

This engineering release includes working source code and a synthetic local sandbox. Terraform has been validated with mocked providers; deployment and live AWS integration remain unverified. The CLI deliberately blocks cloud assessment, plan and deployment. [Delivery status](IMPLEMENTATION-STATUS.md)

## Business use

Security teams need a consistent view of findings, ownership and supporting evidence across accounts and regions. This platform brings AWS-native detection into a scoped findings model and separates risk prioritization from control coverage. The buyer retains ownership of accounts, data, service activation and costs.

## Architecture

```mermaid
flowchart LR
  D[Security Hub CSPM / detection services] --> E[EventBridge]
  E --> Q[SQS + separate dead-letter queues]
  Q --> P[Python processor Lambda]
  P --> T[(DynamoDB findings)]
  U[Analyst browser] --> F[CloudFront + private S3 frontend]
  U --> C[Cognito / PKCE]
  U --> A[API Gateway JWT]
  A --> R[Read Lambda]
  R --> T
  L[CloudTrail + Config] --> S[(Encrypted audit archive)]
```

Six independently configured stacks separate bootstrap, foundation, governance, detection, automation and reporting. Apply dependency order is **00 → 01 → 02 → 03 → 05 → 04**: automation consumes the reporting stack's table and notification outputs. The browser calls the authenticated API directly. [Architecture and boundaries](docs/ARCHITECTURE.md)

## Capabilities

- **Findings intelligence.** ASFF, an OCSF subset and selected direct service adapters; account and region boundaries; bounded pagination; optimistic writes; stale-event rejection and retry deduplication.
- **Explainable prioritization.** Weighted severity, exposure, business criticality and sensitivity. Missing context produces a visible score range and conservative priority.
- **Posture and coverage.** Explicit control inventory, freshness checks and separate coverage denominator. Suppressed failures remain failures.
- **Controlled response.** Local proposals bind action and resource hashes. Independent approval, expiry, drift detection and ownership routing protect simulated execution.
- **Infrastructure.** Security Hub CSPM, GuardDuty, Inspector, Access Analyzer, optional Macie, Config, CloudTrail, encrypted storage, queues and monitoring are represented in Terraform.
- **Evidence.** JSON, CSV and HTML exports, configuration validation, deterministic source packaging and a per-file SHA-256 manifest.

## Security console

![Local security console with synthetic findings](assets/dashboard.png)

The local dashboard supports findings, posture, proposal creation and reports. The cloud console implements authenticated findings reads and current-page export. Cloud posture inventory, cloud remediation and automatic report archival remain integration work. Synthetic fixtures are visibly labeled and excluded from the Lambda package.

## Profiles and integration

| Profile | Enabled detection configuration | Intended scope |
| --- | --- | --- |
| Starter | CSPM and Access Analyzer, with Config and CloudTrail | Initial security baseline |
| Professional | Starter plus GuardDuty and Inspector | Broader detection |
| Enterprise | Professional defaults, extensible account and region inputs | Buyer-reviewed governance |

All examples start in Development Mode. Macie is opt-in. Existing and external services require references and are not created by these modules. Organization enrollment and delegation are buyer prerequisites; the platform does not automatically change Organizations policies. Profiles are configuration presets, not evidence of deployed coverage.

## Quick start

Use Python 3.10+, Node.js and npm from the repository root. Build and installation download public dependencies; no AWS credentials are needed.

**PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m security_platform validate
.\.venv\Scripts\python.exe -m security_platform build
.\.venv\Scripts\python.exe -m security_platform local
```

**Bash**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
.venv/bin/python -m security_platform validate
.venv/bin/python -m security_platform build
.venv/bin/python -m security_platform local
```

Open `http://127.0.0.1:8787`. Stop with Ctrl+C. The persistent synthetic database lives in `.local/security.db`. [CLI and verification](QUICKSTART.md)

## Repository map

| Path | Purpose |
| --- | --- |
| [terraform](terraform/) | Six stack roots, reusable modules, provider locks and mock tests |
| [security_platform](security_platform/) | Findings, scoring, persistence, exports, simulator and CLI |
| [application/frontend](application/frontend/) | React, TypeScript, Vite and Cognito client |
| [config](config/) / [profiles](profiles/) | Strict schema and selectable input presets |
| [tests](tests/) / [examples](examples/) | Behavioral tests and synthetic evidence |
| [docs](docs/) | Architecture, operations and integration boundaries |

## Security and assurance

Read and processor Lambdas have separate roles. The API requires Cognito access tokens and an allowed security group. All authorized security groups currently share the configured fleet scope; this is an operator console, not a tenant-isolated SaaS service. Local identity is a development convenience and does not establish real separation of duties.

Local validation covers Python behavior, frontend compilation and Terraform mock plans. These checks do not establish deployment readiness, regulatory certification or parity with a commercial CNAPP. [Security](SECURITY.md) · [Validation](VALIDATION.md) · [Costs](COST-ESTIMATION.md)

## Commercial distribution

The source package is reproducible for an unchanged source tree and includes a file manifest. This publication is an engineering candidate for inspection and further integration. Commercial licensing, support terms and production acceptance require the owner's agreement. [License status](LICENSE)

## Author and credentials

**Emanuel Gonzalez Michea** · [GitHub](https://github.com/emanuelgm1998-byte) · [LinkedIn](https://www.linkedin.com/in/emanuel-gonzalez-michea/)

<a href="https://www.credly.com/badges/c7b45e88-75bf-41cf-9637-da95e00c4543"><img src="assets/aws-developer.png" width="126" alt="AWS Certified Developer – Associate"></a>
<a href="https://www.credly.com/badges/896d0fff-96f8-4eb8-8428-bc3d9430b7ce"><img src="assets/security-plus.png" width="126" alt="CompTIA Security+ ce"></a>
