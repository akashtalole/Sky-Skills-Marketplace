---
name: terraform-github-pipeline
description: Build or review GitHub Actions workflows that run Terraform on Azure with OpenID Connect - validate and scan, plan every environment on pull requests with a plan comment, apply the saved plan on main through protected GitHub environments, pin actions by commit SHA, and keep the logic in a reusable workflow. Use for new repositories on GitHub or when moving Terraform pipelines from Azure DevOps to GitHub.
license: Apache-2.0
metadata:
  owner: Platform Engineering
  version: "1.0"
---

# Terraform pipelines in GitHub Actions

Same flow as the Azure DevOps version (`terraform-ado-pipeline`), expressed with GitHub primitives:

| Azure DevOps | GitHub Actions |
|:--|:--|
| Service connection with workload identity federation | Entra ID federated credential trusting the GitHub OIDC issuer |
| Environment approvals and branch control | Environment required reviewers and deployment branch policy |
| Required template check | Reusable workflow in a central repository, enforced with a ruleset's required workflow |
| Exclusive lock | `concurrency` group per stack and environment |
| Pipeline artifact | `actions/upload-artifact` within the same run |

| File | Purpose |
|:--|:--|
| [templates/terraform.yml](templates/terraform.yml) | The stack's workflow (`.github/workflows/terraform-<stack>.yml`) |
| [templates/terraform-env.yml](templates/terraform-env.yml) | Reusable workflow: plan or apply one environment (central repository) |

## Identity design

Create one user-assigned managed identity (or app registration) per environment **and** per role:

| Identity | GitHub environment | Federated credential subject | Azure roles |
|:--|:--|:--|:--|
| `id-<stack>-<env>-plan` | `<env>-plan` (no reviewers) | `repo:<org>/<repo>:environment:<env>-plan` | Reader on the target scope, Storage Blob Data Contributor on the state container |
| `id-<stack>-<env>-apply` | `<env>` (required reviewers, `main` only) | `repo:<org>/<repo>:environment:<env>` | Contributor or a custom role on the target scope, Storage Blob Data Contributor on the state container |

Issuer `https://token.actions.githubusercontent.com`, audience `api://AzureADTokenExchange`. Store
`ARM_CLIENT_ID`, `ARM_TENANT_ID` and `ARM_SUBSCRIPTION_ID` as **environment variables** (not secrets;
they are identifiers) on each GitHub environment. With environment-scoped subjects, a workflow on a
feature branch can never obtain the apply identity: GitHub only issues the
`environment:prod` token after the reviewers approve and the branch policy passes.

The azurerm provider and backend read the GitHub OIDC token directly (`ARM_USE_OIDC=true` plus the
`ACTIONS_ID_TOKEN_REQUEST_*` variables GitHub sets when the job has `id-token: write`), so no login
action is needed.

## Rules the workflows follow

1. `permissions:` is `contents: read` at the top; jobs add only what they need
   (`id-token: write`, `pull-requests: write` for the plan comment, `security-events: write` for SARIF).
2. Every third-party action is pinned to a full commit SHA with the tag in a comment. Dependabot
   (`package-ecosystem: github-actions`) keeps the SHAs current.
3. The plan job uploads `tfplan`; the apply job downloads that artifact from the same run and runs
   `terraform apply tfplan`. Never `-auto-approve` without a plan file.
4. The destroy guard fails a plan that deletes or replaces resources unless the run was dispatched
   with `allow_destroy: true`.
5. `concurrency: terraform-<stack>-<env>` with `cancel-in-progress: false` serialises applies.
6. Pull requests from forks do not get OIDC tokens; plans run only for branches in the repository.

## Enforcing the reusable workflow

Keep `terraform-env.yml` in `<org>/platform-workflows`, tag releases (`v1`, `v1.2.0`), and reference
it by SHA or tag from every stack. Add an organization ruleset that **requires the workflow** on
repositories with the `terraform` custom property, so every pull request runs validation even if a
team edits its own workflow file.

## Review checklist for an existing workflow

- [ ] Client secrets (`ARM_CLIENT_SECRET`, `AZURE_CREDENTIALS` JSON) instead of OIDC
- [ ] Federated credential subjects that trust a branch (`ref:refs/heads/*`) for apply identities
- [ ] `permissions: write-all` or no top-level `permissions`
- [ ] Actions referenced by tag or branch instead of SHA
- [ ] Apply without a saved plan, or plan and apply in one job without an environment
- [ ] `pull_request_target` with a checkout of the PR head (lets untrusted code reach secrets)
