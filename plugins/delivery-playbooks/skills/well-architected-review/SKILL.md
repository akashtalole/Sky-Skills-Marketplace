---
name: well-architected-review
description: Review an Azure workload against the five Azure Well-Architected Framework pillars (reliability, security, cost optimization, operational excellence, performance efficiency) using evidence from the code, Terraform or Bicep, Azure Resource Graph, Azure Advisor, Defender for Cloud and monitoring data; score each pillar, identify trade-offs, and produce a prioritised remediation backlog. Use before a go-live, after a major incident, during cost reviews, or as a periodic architecture health check.
license: Apache-2.0
metadata:
  owner: Architecture Office
  version: "1.0"
---

# Azure Well-Architected review

A review is only useful if every finding has evidence and a next step. Use
[templates/waf-review.md](templates/waf-review.md).

## 1. Scope and context

Workload name and boundary (components, subscriptions, dependencies), criticality, user flows
that matter most (the **critical flows**), SLO targets, compliance obligations, cost envelope.
If targets are missing, agreeing them is the first finding.

## 2. Gather evidence (read-only)

- Architecture: diagrams, ADRs, IaC (`infra/`), application configuration.
- Running estate: Azure Resource Graph inventory, SKUs, zones and regions, network paths
  (Azure MCP server in read-only mode).
- Recommendations: Azure Advisor (vendored `azure-advisor` skill) and Defender for Cloud secure
  score and recommendations.
- Operations: Application Insights availability and failure rates, alert rules, incident history,
  deployment frequency and change failure rate, backup and restore test records.
- Cost: actual spend by resource and trend (vendored `azure-cost` skills).

## 3. Review each pillar

| Pillar | Key questions (examples) |
|:--|:--|
| **Reliability** | Are critical flows identified with SLOs? Zone redundancy for each tier? Multi-region needed and tested? Health probes, retries, timeouts, idempotency? Backups and **tested** restores meeting RPO/RTO? Dependency failure modes known? |
| **Security** | Identity-first (managed identities, no keys)? Private networking for data? Least privilege and PIM? Secrets in Key Vault? Threat model current? Defender plans on? Supply chain controls in CI/CD? |
| **Cost optimization** | Right-sized SKUs from utilisation? Autoscale and scale-to-zero where possible? Reservations or savings plans for steady load? Non-production schedules? Budgets and alerts? Cost per transaction known? |
| **Operational excellence** | Everything in IaC and deployed by pipelines? Safe deployment (progressive, rollback)? Observability across the critical flows? Runbooks and on-call? Drift detection? |
| **Performance efficiency** | Performance targets per flow? Load tested at expected peak? Caching, CDN, async processing where appropriate? Data partitioning and indexing? Scale limits and quotas known? |

The vendored `azure:azure-compliance` and Microsoft Learn MCP (`microsoft-docs`) provide
service-specific guidance; cite the service guide for each recommendation.

## 4. Score and trade-offs

Score each pillar 1–5 with evidence. Call out **trade-offs** explicitly (for example multi-region
improves reliability but doubles cost; private endpoints improve security but add DNS
complexity) and record the chosen balance as ADRs.

## 5. Backlog

Each finding: pillar, risk (high/medium/low), evidence, recommendation, effort, owner. Order by
risk to critical flows first, then cost of delay. Create work items after confirmation
(`azure-devops-platform:ado-boards-planning`). Schedule the next review.

## Review checklist

- [ ] Critical flows and SLO targets defined (or their absence logged as a finding)
- [ ] Evidence for every score: IaC line, query result, metric, or document
- [ ] Backups and restores verified, not assumed
- [ ] Trade-offs explicit and recorded
- [ ] Findings prioritised, owned and in the backlog
