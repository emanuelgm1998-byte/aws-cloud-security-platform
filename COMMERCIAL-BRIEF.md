# Cloud Security & CSPM — evaluation brief

[Español](COMMERCIAL-BRIEF.es.md) · [Technical scope](README.md) · [Recorded validation](VALIDATION.md)

## The decision this supports

Can your team explain why a finding needs attention, distinguish assessment coverage from risk, and review a proposed response before execution? This local engineering edition gives security teams an inspectable workflow for answering those questions.

The repository includes a Python findings engine, its own React dashboard, remediation simulation and six Terraform roots. Live AWS integration and scanner completion remain acceptance work. The dashboard is an independent application, not the AWS Management Console.

## A bounded first pilot

Start with the supplied synthetic findings. Select one finding, inspect its normalized fields and risk context, compare posture with coverage, prepare a response proposal and export the evidence. Local actor identities and remediation are simulated.

| Review item | Deliverable to inspect | Acceptance question |
| --- | --- | --- |
| Finding and ownership | Normalized record with account, Region and resource context | Does the record retain the information the response owner needs? |
| Priority and coverage | Score explanation, visible uncertainty and coverage denominator | Can the reviewer explain priority without treating missing evidence as a pass? |
| Proposed response | Bound proposal and simulated approval/execution evidence | Are the target, action, approval and drift checks understandable? |
| Evidence handover | JSON, CSV or HTML export | Can another reviewer reproduce the decision from the recorded inputs? |

The pilot is an evaluation of the local workflow. Source onboarding, authenticated approvals and real remediation belong in a separately scoped integration phase.

## What to provide for an integration proposal

Describe the account and Region scope, existing security-service owners, source formats, control inventory and response responsibilities. Agree data handling, retention and access boundaries before supplying operational findings.

A proposal should name the selected source, account boundary, read permissions, expected finding fixtures and recovery procedure. Acceptance must include authorized live-source tests, identity enforcement, scanner results and operational handover; local mock tests cannot establish these outcomes.

## Commercial scope

Architecture review, a bounded pilot, implementation and handover can be scoped independently. The agreement should identify deliverables, exclusions, reviewers, defect handling, licensing and support terms. No production monitoring service, regulatory certification or SLA is included by publishing this source.

The buyer owns accounts, credentials, activation of AWS services and their costs. [Repository license](LICENSE) governs the published material; commercial rights require agreement.

## Start with one security workflow

[Discuss the scope with Emanuel Gonzalez Michea](https://www.linkedin.com/in/emanuel-gonzalez-michea/) and describe the finding source, decision you need to improve and intended response owner. Keep credentials and operational findings out of public channels.

[Compare portfolio solutions](https://github.com/emanuelgm1998-byte/emanuelgm1998-byte/blob/main/SOLUTIONS.md)
