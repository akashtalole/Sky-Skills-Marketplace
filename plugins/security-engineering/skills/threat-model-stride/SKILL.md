---
name: threat-model-stride
description: Build a threat model for a system, feature or architecture change using data flow diagrams, trust boundaries and STRIDE, rate threats by likelihood and impact, map mitigations to Azure and Microsoft controls, and turn open threats into backlog items. Works for greenfield designs (from an architecture description or ADR) and brownfield systems (from code, IaC and runtime inventory). Use before building something new, when a change crosses a trust boundary, or for a periodic review.
license: Apache-2.0
metadata:
  owner: Security Engineering
  version: "1.0"
---

# STRIDE threat modelling

Output a threat model in the shape of [templates/threat-model.md](templates/threat-model.md).
Be concrete: every threat names the element, the attacker's path, and the control that stops it.

## 1. Scope and assets

- What is being modelled (system, feature, change) and what is out of scope.
- **Assets**: data (classify: public, internal, confidential, restricted; personal data), secrets
  and keys, privileged functions, availability-critical paths.
- **Actors**: users by role, administrators, partner systems, pipelines and their identities,
  Microsoft-managed services, and attackers (external, malicious insider, compromised dependency).

**Greenfield:** derive this from the architecture description, ADRs and API contracts.
**Brownfield:** derive it from the code and the running estate: entry points (controllers, functions,
queues, scheduled jobs), IaC (`azurerm`/Bicep resources, network rules, identities), and Resource
Graph inventory. Note where the documentation and the code disagree; the code wins.

## 2. Data flow diagram

Draw it as Mermaid in the document: external entities, processes, data stores, data flows with
protocol and authentication, and **trust boundaries** (internet ↔ edge, edge ↔ app, app ↔ data,
tenant ↔ tenant, CI/CD ↔ production). Every flow that crosses a boundary gets analysed.

## 3. STRIDE per element

| Threat | Applies to | Typical Azure / Microsoft mitigations |
|:--|:--|:--|
| **S**poofing | External entities, processes | Entra ID authentication, managed identities, workload identity federation, mTLS, Conditional Access, token audience validation |
| **T**ampering | Data flows, data stores, processes | TLS 1.2+, signed artifacts and provenance, immutable storage, Azure Policy deny, resource locks, input validation |
| **R**epudiation | Processes, external entities | Diagnostic settings to Log Analytics, Activity Log retention, Entra sign-in logs, correlation IDs, append-only audit stores |
| **I**nformation disclosure | Data flows, data stores | Private endpoints, public network access disabled, Key Vault for secrets, encryption with CMK where required, least-privilege data roles, output encoding |
| **D**enial of service | Processes, data stores, data flows | Azure Front Door / WAF, DDoS Protection, rate limits in API Management, autoscale limits, quotas, queue-based load levelling |
| **E**levation of privilege | Processes | Azure RBAC least privilege, PIM for admin roles, no Owner/UAA for workloads, authorization checks server-side, sandboxed execution, ABAC conditions |

Also consider for AI features: prompt injection through retrieved content, data exfiltration
through tool calls, over-permissioned agent identities, and unsafe output handling.

## 4. Rate and decide

For each threat: likelihood (1–3) × impact (1–3) = risk (1–9). Decide **mitigate**, **accept**
(named risk owner, expiry date), **transfer**, or **avoid** (change the design). A mitigation
must be verifiable: a test, a policy, a configuration that a reviewer can check.

## 5. Output

1. The document from the template, committed next to the code or ADRs (`docs/threat-model.md`).
2. Backlog items for every open mitigation, tagged `security` and `threat-model`, with the threat
   ID in the title; create them through `azure-devops-platform:ado-boards-planning` or GitHub issues
   after confirmation.
3. Security test ideas per high-risk threat (abuse cases for the test plan).

## Review checklist

- [ ] Every trust-boundary crossing has spoofing, tampering and information-disclosure analysis
- [ ] Pipelines and their identities are in the model, not just runtime
- [ ] Each high risk has a verifiable mitigation or a named, time-bound acceptance
- [ ] Open mitigations exist as backlog items with owners
- [ ] Model updated when the architecture changes (review date set)
