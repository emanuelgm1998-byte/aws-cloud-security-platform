# Local execution and verification

Run commands from the repository root with the virtual environment Python shown in the README.

```bash
python -m security_platform configure --profile professional --output platform.local.yaml
python -m security_platform --config platform.local.yaml validate
python -m security_platform generate
python -m security_platform ingest
python -m security_platform findings
python -m security_platform report --format html --output .local/report.html
python -m security_platform posture examples/control-inventory.json --as-of 2026-12-08T13:00:00Z
python -m security_platform test
python -m security_platform terraform-check
python -m security_platform package
```

Terraform 1.10+ is required for mock validation; development used 1.17.1 and AWS provider 6.28.0. `terraform-check` performs backend-disabled initialization, validation and mocked test plans. It strips inherited AWS credential environment variables. Never substitute a real provider plan during development.

`build` installs frontend dependencies, compiles TypeScript and vendors the Lambda dependency set. `local` requires that build. Browser posture uses the real clock: dated synthetic fixtures become stale, yielding unknown posture and reduced coverage. The explicit `--as-of` example reproduces the fixture evaluation window.

Use `propose RESOURCE ACTION --actor requester`, then `approve ID --actor reviewer --hash HASH`, then `simulate ID --actor reviewer`. Review the proposal JSON before approving. All identities in this local simulator are caller-supplied test identities. External or IaC-managed resources cannot execute through this simulator.

`scan` records available scanner results and returns failure when a scanner is missing or fails. Source packaging excludes credentials, local databases, dependencies, Terraform state and generated build artifacts. Rebuild artifacts after extraction. Linux commands are provided but were not executed natively during this release.
