---
name: security-findings-triage
description: Triage security findings from Microsoft Defender for Cloud, GitHub Advanced Security (GitHub or Azure DevOps), Dependabot, CodeQL, secret scanning, Checkov and penetration tests - normalise, deduplicate, rank by exploitability and exposure rather than raw severity, assign owners and SLA dates, and create or update work items. Use for weekly security triage, a new scanner rollout that produces hundreds of alerts, audit preparation, or a brownfield estate's first security baseline.
license: Apache-2.0
metadata:
  owner: Security Engineering
  version: "1.0"
---

# Security findings triage

Scanners produce noise; teams need a short, ranked list they own. Output the table in
[templates/triage.md](templates/triage.md).

## 1. Collect (read-only)

| Source | How |
|:--|:--|
| Defender for Cloud recommendations and alerts | Azure MCP server (read-only) or Azure Resource Graph `securityresources` table |
| Advanced Security in Azure DevOps | Azure DevOps MCP server Advanced Security tools; vendored `azure-devops:security-alert-review` |
| GitHub code, secret and dependency alerts | GitHub MCP server or `gh api` (code-scanning, secret-scanning, dependabot alerts endpoints) |
| IaC scanners | SARIF from the pipeline (Checkov, tflint) |
| Pen test / manual | The report, one finding per row |

## 2. Normalise and deduplicate

One row per **root cause**, not per alert: the same vulnerable package in 12 repositories is one
finding with 12 locations if one upgrade fixes it; 40 storage accounts with public access from
one module is one finding in the module. Keep links to every source alert.

## 3. Rank by real risk

Start from the scanner severity, then adjust:

| Factor | Raise if | Lower if |
|:--|:--|:--|
| Exploitability | Known exploited (CISA KEV), public exploit, high EPSS | No known exploit path, requires local access |
| Exposure | Internet-facing, reachable without auth | Private network only, behind auth and WAF |
| Reachability | Vulnerable function is called; secret is valid | Code path unused; dev-only dependency; secret already revoked |
| Asset criticality | Production, restricted data, privileged identity | Sandbox, test data |
| Compensating controls | None | WAF rule, policy deny, network isolation verified |

Result: **P1** (fix now), **P2**, **P3**, **P4**, or **not applicable** (with evidence). A
secret that is or may be valid is always P1: rotate first, then clean up.

## 4. SLA, owner, decision

| Priority | Fix within | Typical |
|:--|:--|:--|
| P1 | 72 hours (mitigate in 24 h) | Exploitable internet-facing RCE, valid leaked secret, public data store with restricted data |
| P2 | 30 days | High severity reachable vulnerability, privileged misconfiguration |
| P3 | 90 days | Medium, defence in depth |
| P4 | Next planned maintenance | Low, hygiene |

Every finding gets one owning team (from the repository or resource tags; ask if missing), a due
date, and a decision: fix, mitigate, accept (named risk owner, expiry ≤ 12 months), or false
positive (evidence; dismiss at the source with the reason so it does not return).

## 5. Work items

Show the planned work items (one per root cause, grouped by owner) and ask before creating them.
Title format: `[SEC-P2] <root cause> (<n> locations)`. Link source alerts. Update existing items
instead of creating duplicates: search by the finding's fingerprint (CVE, rule ID + location).

## 6. Report

Summary for leadership: open findings by priority and owner, SLA breaches, trend since last
triage, top three systemic causes (for example "module X sets public access") and the
guardrail that would remove each class (policy, template, default).

## Review checklist

- [ ] Duplicates merged to root causes, sources linked
- [ ] Priorities justified by exploitability, exposure and reachability, not raw severity alone
- [ ] Valid secrets rotated before anything else
- [ ] Each finding has owner, due date and decision; acceptances have expiry
- [ ] Systemic causes mapped to guardrails
