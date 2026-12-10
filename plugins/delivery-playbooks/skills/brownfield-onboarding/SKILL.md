---
name: brownfield-onboarding
description: Onboard an existing application or Azure estate that a team has inherited or must bring under control - discover resources, code, pipelines and identities read-only; assess risk and readiness; stabilise the urgent issues; put infrastructure under Terraform with zero-diff imports and deployments under governed pipelines; close identity and security gaps; then hand over to a modernization roadmap. Orchestrates the Terraform, Azure DevOps, security, developer and low-code skills in order. Use for acquisitions, team transfers, audit findings, ClickOps estates, or the start of a migration.
license: Apache-2.0
metadata:
  owner: Architecture Office
  version: "1.0"
---

# Brownfield onboarding playbook

First do no harm: the first two phases are **read-only**. Every change after that is planned,
reviewed and reversible. Track progress in [templates/onboarding-tracker.md](templates/onboarding-tracker.md).

## Phase 1: discover (read-only, days 1–5)

| What | How |
|:--|:--|
| Azure resources, topology, cost | Resource Graph (`terraform-platform:terraform-brownfield-import` inventory query), Azure MCP server in read-only mode, vendored `azure:azure-resource-visualizer`, `azure-cost` skills |
| Code and how it is built | `pro-code-delivery:brownfield-codebase-assessment` |
| Pipelines, repos, boards | Azure DevOps MCP server (read-only) or GitHub; `azure-devops-platform:ado-repo-governance` audit |
| Identities and access | `security-engineering:azure-identity-review` |
| Security posture | Defender for Cloud, Advanced Security alerts → `security-engineering:security-findings-triage` |
| Power Platform (if any) | `low-code-fusion:power-platform-governance` discovery |
| People and process | Who deploys, how, how often; incidents in the last 6 months; runbooks |

## Phase 2: assess (days 5–8)

- One page per system: what it is, owners, health scores, top risks, quick wins.
- **Stop-the-bleeding list:** valid leaked secrets, internet-exposed data stores, standing
  owners, unsupported runtimes facing the internet, no backups. These go first.

## Phase 3: stabilise (weeks 2–3)

- Fix the stop-the-bleeding list (rotate secrets, close exposure, enable backups, PIM).
- Add monitoring and alerts where there are none; write minimal runbooks for restart, rollback,
  restore.
- Agree a change freeze on manual changes for the systems being brought under control.

## Phase 4: bring under control (weeks 3–8)

1. Import infrastructure into Terraform per stack with the zero-diff gate:
   `terraform-platform:terraform-brownfield-import`; align with `terraform-azure-standards`.
2. Move deployments onto governed pipelines: `terraform-ado-pipeline` / `terraform-github-pipeline`
   for infrastructure, `azure-devops-platform:ado-pipeline-templates` for applications.
3. Codify the Azure DevOps project (policies, environments, service connections with workload
   identity federation): `azure-devops-platform:ado-project-as-code`.
4. Move pipeline secrets to federated credentials; remove human write access to production
   (`security-engineering:azure-identity-review` plan).
5. Align with the landing zone: subscription placement and policy in audit mode first
   (`terraform-platform:azure-landing-zone`, brownfield section).
6. Power Platform: unmanaged-in-production clean-up (`low-code-fusion:power-platform-alm`).

## Phase 5: plan the future

`pro-code-delivery:modernization-roadmap` from the assessment, with drivers, phases and exit
criteria; epics into the backlog (`azure-devops-platform:ado-boards-planning`).

## Exit criteria

- [ ] Inventory, assessment and risks documented and agreed with owners
- [ ] Stop-the-bleeding items closed
- [ ] Infrastructure in Terraform with zero-diff imports; drift detection on
- [ ] Deployments only via governed pipelines; no secrets in CI/CD; humans read-only in production
- [ ] Monitoring, alerts and runbooks in place
- [ ] Modernization roadmap agreed and in the backlog
