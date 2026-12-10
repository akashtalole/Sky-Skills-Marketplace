---
name: azure-identity-review
description: Review identity and access across Azure and Microsoft Entra ID - privileged Azure RBAC assignments by scope, standing versus PIM-eligible admin access, app registrations and service principals with secrets or certificates (and their expiry), managed identities and their roles, federated credentials and their subjects, guest access, and break-glass accounts. Produces a prioritised least-privilege remediation plan. Use for periodic access reviews, before an audit, after an incident, or when adopting an existing (brownfield) subscription.
license: Apache-2.0
metadata:
  owner: Security Engineering
  version: "1.0"
---

# Azure and Entra ID identity review

Identity is the perimeter. This review is **read-only**: it reports and proposes; changes go
through the owning team's IaC or the identity governance process.

## Data to collect

| What | How (read-only) |
|:--|:--|
| Azure role assignments at management group, subscription and resource group scope | Azure Resource Graph: [templates/privileged-assignments.kql](templates/privileged-assignments.kql) (`authorizationresources` table), or the Azure MCP server in read-only mode |
| Principal names and types | Microsoft Graph (`az ad sp show --id`, `az ad group show`, `az ad user show`) |
| PIM eligible vs active assignments | Entra admin center / Graph PIM APIs |
| App registrations: secrets, certificates, expiry, owners | `az ad app list` / `az ad app credential list --id`, or Graph |
| Federated credentials | `az ad app federated-credential list --id` (apps); `az identity federated-credential list` (managed identities) |
| Sign-in activity of service principals | Entra sign-in logs (service principal sign-ins) in Log Analytics |

Never export secret values; only metadata (key IDs, expiry dates).

## Findings to look for

| Severity | Finding |
|:--|:--|
| Critical | Standing `Owner`, `User Access Administrator` or `Role Based Access Control Administrator` for users at management group or subscription scope (should be PIM-eligible) |
| Critical | Service principal or managed identity with `Owner`/`UAA` at subscription scope or above, outside the platform's own deployment identities |
| Critical | Client secrets used by pipelines where workload identity federation is available |
| High | App registration secrets with expiry more than 12 months away, or already expired but still present |
| High | Federated credential subjects that are too broad (for example a GitHub subject for any branch or any environment) or that point at repositories outside the organization |
| High | Guests or external identities with write roles in production |
| Medium | `Contributor` at subscription scope for workloads that only need a resource group |
| Medium | Role assignments to deleted principals ("Identity not found") |
| Medium | Custom roles with `*` actions or `Microsoft.Authorization/*/write` |
| Low | Assignments to individual users instead of groups |

Also confirm **break-glass accounts**: at least two, excluded from Conditional Access lock-out
policies as designed, with sign-in alerts, credentials stored offline, tested regularly.

## Remediation plan

Group fixes by owner and order by severity. For each: current state, target state, the IaC
location or process that owns it, and a verification (query that should return nothing after
the fix). Typical moves:

- Convert standing admin roles to PIM-eligible with approval and MFA.
- Replace pipeline secrets with federated credentials (`terraform-platform:terraform-ado-pipeline`,
  `terraform-platform:terraform-github-pipeline`), then delete the secrets.
- Narrow scope: subscription → resource group; `Contributor` → specific data roles.
- Add ABAC conditions where a workload legitimately assigns roles.
- Remove orphaned assignments and expired credentials.

## Review checklist

- [ ] All privileged assignments listed with principal names, types and scope
- [ ] No standing human Owner/UAA at subscription scope or above
- [ ] No pipeline secrets where federation is possible; remaining secrets expire within 12 months
- [ ] Federated credential subjects are environment- or branch-specific
- [ ] Break-glass accounts verified
- [ ] Every finding has an owner, a target date and a verification query
