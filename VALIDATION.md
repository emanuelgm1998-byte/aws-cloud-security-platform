# Validation evidence

Recorded for the engineering candidate on 2026-12-09.

| Check | Observed result |
| --- | --- |
| Python behavioral suite | 38 passed |
| Ruff | Passed |
| TypeScript and Vite production build | Passed |
| npm installation audit | 0 reported vulnerabilities at installation time |
| Six Terraform roots | Initialized without backend, validated and mock plans passed |
| Local Chrome flow | Findings → detail → proposal → reports passed |
| Local dashboard visual inspection | Desktop screenshot reviewed |
| Checkov | Not completed: installed launcher failed to import its module |
| Trivy, Gitleaks, TFLint, OPA | Not validated in this release |
| Live AWS, Cognito and cross-account integration | Not run |
| Native Linux installation | Not run |

Browser checks exercised the local synthetic service. Mock Terraform tests validate schema and plan construction, not actual IAM delivery or AWS behavior. Scanner gaps and untested cloud integrations remain production acceptance blockers. No numerical overall quality score is claimed.
