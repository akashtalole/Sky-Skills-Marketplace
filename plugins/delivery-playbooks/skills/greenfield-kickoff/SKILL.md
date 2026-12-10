---
name: greenfield-kickoff
description: Run a greenfield engagement from idea to first production release in about two weeks on Azure, Azure DevOps or GitHub, and Power Platform - capture goals and quality attributes, make and record the key architecture decisions, vend the landing zone, create the project and repositories as code, wire Terraform and application pipelines with workload identity federation, threat-model, build the walking skeleton, and seed the backlog. Orchestrates the platform, DevOps, security, developer and low-code skills in order with a decision log. Use when a new product, service or business application is starting.
license: Apache-2.0
metadata:
  owner: Architecture Office
  version: "1.0"
---

# Greenfield kickoff playbook

Show the plan (with the steps below adapted to the request) and confirm before creating
anything. Keep a **decision log** ([templates/kickoff-plan.md](templates/kickoff-plan.md)) as you go.

## Day 0: frame

1. Goals, users, first release scope, success measures, deadline.
2. Quality attributes with numbers (availability, latency, RPO/RTO, data residency, compliance).
3. Constraints: Azure DevOps or GitHub; Terraform (default) or Bicep; landing zone archetype
   (corp/online); low-code or pro-code or both (`low-code-fusion:fusion-team-delivery`).
4. Team and roles; who approves production.

## Days 1–3: decide and provision the runway

| Step | Skill | Output |
|:--|:--|:--|
| Architecture decisions (hosting, data, integration, identity) | `pro-code-delivery:greenfield-service-blueprint`, `architecture-docs:adr`; vendored `azure:azure-enterprise-infra-planner` for larger estates | ADR-0001…0005 |
| Cost estimate | vendored `azure-cost:cost-estimation` | Monthly estimate per environment |
| Landing zone (subscription per environment) | `terraform-platform:azure-landing-zone` (vending) | Subscriptions, spokes, deploy identities |
| Project, repositories, policies, environments, service connections | `azure-devops-platform:ado-project-as-code` (Azure DevOps) or GitHub rulesets and environments | Project as code, applied by pipeline |
| Terraform standards and pipeline | `terraform-platform:terraform-azure-standards` + `terraform-ado-pipeline` or `terraform-github-pipeline` | `infra/` with plan → approve → apply |
| Application pipeline | `azure-devops-platform:ado-pipeline-templates` (extends the central template) | CI/CD to dev on merge, prod on approval |
| Low-code environments and ALM (if used) | `low-code-fusion:power-platform-governance`, `power-platform-alm` | Dev/test/prod environments, solution pipeline |

## Days 3–5: secure by design

- Threat model the first release: `security-engineering:threat-model-stride`.
- Review IaC and pipelines: `security-engineering:iac-security-review`,
  `security-engineering:pipeline-supply-chain`.
- Mitigations go into the backlog as stories, not a document nobody reads.

## Days 5–10: walking skeleton to production

- One thin slice end to end: UI or API → service → data, deployed by the pipelines to dev and
  production, observable (traces, logs, alerts), behind authentication.
- Definition of done: `pro-code-delivery:greenfield-service-blueprint` checklist.

## Days 8–10: backlog and cadence

- Decompose the release into epics, features and stories with acceptance criteria:
  `azure-devops-platform:ado-boards-planning` (or GitHub issues). Include enablers and security
  mitigations.
- Iterations created, first sprint planned against capacity.
- Working agreements: PR rules, definition of done, on-call for production.

## Exit criteria

- [ ] Decisions recorded as ADRs; cost estimate accepted
- [ ] Landing zone vended; all infrastructure in Terraform and applied by pipelines
- [ ] Project, repositories and policies as code; production protected by approvals and checks
- [ ] Walking skeleton live in production via the pipeline, monitored
- [ ] Threat model done; mitigations in the backlog
- [ ] Backlog for the first release; first sprint planned
