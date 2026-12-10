---
title: Playbooks
layout: default
nav_order: 4
permalink: /playbooks/
description: "End-to-end greenfield and brownfield delivery playbooks that chain the persona skills together."
---

# Greenfield and brownfield playbooks
{: .no_toc }

Two end-to-end routes through the marketplace. Each phase names who leads it and the skills that do the work, so a
cross-functional team (platform, security, pro-code and low-code) can move in parallel without stepping on each other.
{: .fs-6 .fw-300 }

Install the playbooks with `delivery-playbooks`; ask the agent to "run the greenfield kickoff" or "onboard this
brownfield estate" and it walks the phases below, calling the persona skills as it goes.

1. TOC
{:toc}

{%- capture s -%}{{ '/catalog/' | relative_url }}{%- endcapture %}

## Greenfield

Idea to first production release in about two weeks. Skill: [`greenfield-kickoff`]({{ s }}delivery-playbooks/greenfield-kickoff/).

| Phase | Lead | Skills |
|:--|:--|:--|
| **Day 0: frame.** Goals, users, quality attributes, constraints, team topology. | Architect | [`greenfield-kickoff`]({{ s }}delivery-playbooks/greenfield-kickoff/), [`greenfield-service-blueprint`]({{ s }}pro-code-delivery/greenfield-service-blueprint/), [`fusion-team-delivery`]({{ s }}low-code-fusion/fusion-team-delivery/) |
| **Days 1–3: decide and provision the runway.** ADRs, subscription vending, Azure DevOps project and repositories as code, Terraform standards. | Architect, platform | [`adr`]({{ s }}architecture-docs/adr/), [`azure-landing-zone`]({{ s }}terraform-platform/azure-landing-zone/), [`ado-project-as-code`]({{ s }}azure-devops-platform/ado-project-as-code/), [`terraform-azure-standards`]({{ s }}terraform-platform/terraform-azure-standards/) |
| **Days 3–5: secure by design.** Threat model, secure IaC defaults, signed and attested builds. | Security | [`threat-model-stride`]({{ s }}security-engineering/threat-model-stride/), [`iac-security-review`]({{ s }}security-engineering/iac-security-review/), [`pipeline-supply-chain`]({{ s }}security-engineering/pipeline-supply-chain/) |
| **Days 5–10: walking skeleton to production.** Plan/approve/apply pipelines with workload identity federation, enforced pipeline templates, Power Platform ALM where low-code is in scope. | Platform, developers, makers | [`terraform-ado-pipeline`]({{ s }}terraform-platform/terraform-ado-pipeline/), [`terraform-github-pipeline`]({{ s }}terraform-platform/terraform-github-pipeline/), [`ado-pipeline-templates`]({{ s }}azure-devops-platform/ado-pipeline-templates/), [`power-platform-alm`]({{ s }}low-code-fusion/power-platform-alm/) |
| **Days 8–10: backlog and cadence.** Epics, features and stories on Boards through MCP; iterations; definition of done. | Delivery lead | [`ado-boards-planning`]({{ s }}azure-devops-platform/ado-boards-planning/), [`ado-mcp-workflows`]({{ s }}mcp-azure-devops/ado-mcp-workflows/) |
| **Exit.** Well-Architected baseline before go-live. | Architect | [`well-architected-review`]({{ s }}delivery-playbooks/well-architected-review/) |

## Brownfield

Take control of an inherited application or Azure estate, then modernize it. Skill:
[`brownfield-onboarding`]({{ s }}delivery-playbooks/brownfield-onboarding/).

| Phase | Lead | Skills |
|:--|:--|:--|
| **Phase 1: discover (read-only).** Resources, code, pipelines, identities. Nothing changes yet. | Architect, platform | [`brownfield-onboarding`]({{ s }}delivery-playbooks/brownfield-onboarding/), [`brownfield-codebase-assessment`]({{ s }}pro-code-delivery/brownfield-codebase-assessment/), [`azure-identity-review`]({{ s }}security-engineering/azure-identity-review/), [`azure-mcp-operations`]({{ s }}mcp-azure/azure-mcp-operations/) |
| **Phase 2: assess.** Risk, readiness and a scored Well-Architected view; one ranked findings list. | Architect, security | [`well-architected-review`]({{ s }}delivery-playbooks/well-architected-review/), [`security-findings-triage`]({{ s }}security-engineering/security-findings-triage/) |
| **Phase 3: stabilise.** Branch policies, secret scanning, pipeline hardening, the urgent fixes. | Platform, security | [`ado-repo-governance`]({{ s }}azure-devops-platform/ado-repo-governance/), [`pipeline-supply-chain`]({{ s }}security-engineering/pipeline-supply-chain/), [`incident-postmortem`]({{ s }}devops-toolkit/incident-postmortem/) |
| **Phase 4: bring under control.** Terraform import with a zero-diff gate, governed pipeline templates, Power Platform environments and DLP. | Platform, makers | [`terraform-brownfield-import`]({{ s }}terraform-platform/terraform-brownfield-import/), [`ado-pipeline-templates`]({{ s }}azure-devops-platform/ado-pipeline-templates/), [`power-platform-governance`]({{ s }}low-code-fusion/power-platform-governance/) |
| **Phase 5: plan the future.** Modernization roadmap; optional move from Azure DevOps to GitHub. | Architect, developers | [`modernization-roadmap`]({{ s }}pro-code-delivery/modernization-roadmap/), [`ado-to-github-migration`]({{ s }}azure-devops-platform/ado-to-github-migration/) |

## Working rules for both

- **Read before write.** Discovery uses read-only identities and the read-only MCP configuration; changes go through
  pull requests and pipelines, never through the agent's own credentials.
- **Everything as code.** Landing zones, subscriptions, Azure DevOps projects, policies and pipelines are Terraform or
  YAML in a repository, so the agent's output is reviewable.
- **One backlog.** Findings from every skill land as work items on the same board, ranked once.
- **Evidence over memory.** Skills ground provider arguments and module versions in the Terraform MCP server and
  Microsoft Learn rather than the model's training data.
