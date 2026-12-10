---
name: ado-repo-governance
description: Define, apply and audit repository governance in Azure Repos across many repositories - branch policies on main and release branches, merge strategy, required reviewers by path, credential and secret checks, GitHub Advanced Security for Azure DevOps (secret push protection, dependency and code scanning), permissions and repository settings. Produces a compliance report per repository and a remediation plan. Use when setting up a new organization, auditing an existing (brownfield) estate, or preparing for a security or compliance review.
license: Apache-2.0
metadata:
  owner: Platform Engineering
  version: "1.0"
---

# Repository governance in Azure Repos

The baseline every repository must meet, how to check it at scale, and how to fix gaps without
surprising teams. Apply the baseline as code with `ado-project-as-code`; use this skill to define
it, audit it, and roll it out.

## Baseline

| Control | Setting | Why |
|:--|:--|:--|
| Default branch | `main`, protected | One integration branch to govern |
| Minimum reviewers | 2 (1 for teams under 4 people); requester cannot approve; last pusher cannot approve; reset approvals on push | Two-person review, no self-approval after late pushes |
| Required reviewers by path | Platform or security group on `/pipelines/`, `/infra/`, auth code | Owners review sensitive areas |
| Build validation | PR build required, expires after 12 h | Nothing merges unbuilt |
| Comment resolution | Required | Review feedback is addressed |
| Work item linking | Required | Traceability to Boards |
| Merge strategy | Squash only (or rebase only) | Linear, revertable history |
| Release branches | `release/*` with the same policies, created by pipeline | Hotfixes are reviewed too |
| Credentials | Credential check repository policy on; GitHub Advanced Security secret push protection on | Secrets never land in history |
| Scanning | Dependency scanning and CodeQL (default setup or the central template) | Vulnerabilities found at PR time |
| Permissions | Contributors cannot bypass policies or force-push; only a break-glass group can bypass, audited | Policies mean something |
| Repository settings | Forks disabled for internal repos; maximum file size and reserved names policies on | Hygiene |

## Audit an estate (read-only)

1. **Inventory** repositories per project with the Azure DevOps MCP server (repository tools) or
   [templates/audit-policies.sh](templates/audit-policies.sh), which uses the Azure CLI
   (`az repos list`, `az repos policy list`) and prints one line per repository and missing control.
2. For **GitHub Advanced Security** status, use the MCP server's Advanced Security tools or the
   security overview in the organization settings; for open alerts, the vendored
   `azure-devops:security-alert-review` skill.
3. Classify each repository: **active** (commits in 90 days), **dormant**, **archived candidate**.
   Dormant repositories still need credential checks; archived candidates should be disabled.
4. Report as a table: repository, project, owner team, missing controls, open critical alerts,
   last commit. Sort by risk: production deployment rights first, then open secret alerts.

## Roll out without breaking teams

1. Announce the baseline and the date; publish the audit table so teams see their gaps.
2. Turn on **non-blocking** first where the policy supports it (`blocking = false`), for two
   weeks, so teams see what would have failed.
3. Switch to blocking per project, in the project's `ado-project-as-code` stack, one control
   kind per PR.
4. Bypass permissions: remove them from everyone except a break-glass group; review its use
   in the audit log every month.
5. Re-run the audit; track the percentage of compliant repositories as a KPI.

## When a secret is found

Treat any secret in history as **compromised**: rotate it at the source first, then remove it
from history only if policy requires (rewriting history affects every clone), and close the
alert with the rotation as evidence. Push protection prevents the next one.

## Review checklist

- [ ] Baseline written down and agreed with security
- [ ] Every active repository audited; gaps owned by a team with a date
- [ ] Policies managed as code, not by hand
- [ ] Secret push protection and credential checks on everywhere, including dormant repositories
- [ ] Bypass limited to a break-glass group and reviewed
