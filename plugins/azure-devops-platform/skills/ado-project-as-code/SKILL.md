---
name: ado-project-as-code
description: Manage Azure DevOps projects as Terraform code with the microsoft/azuredevops provider - project settings, repositories, branch policies, environments with approval, branch-control, exclusive-lock and required-template checks, workload identity federation service connections paired with Azure managed identities, Key Vault-linked variable groups, teams and area paths. Use when onboarding a new team or product (greenfield), codifying an existing hand-configured project (brownfield), or reviewing project configuration drift.
license: Apache-2.0
metadata:
  owner: Platform Engineering
  version: "1.0"
---

# Azure DevOps projects as code

One Terraform stack per Azure DevOps project, in a platform repository, applied by a pipeline.
Teams request changes by PR; nobody configures policies, environments or service connections by
hand. Start from [templates/main.tf](templates/main.tf) and [templates/project.auto.tfvars](templates/project.auto.tfvars).

## What the template creates

| Concern | Resources | Standard |
|:--|:--|:--|
| Project | `azuredevops_project` | Private, Git, process template agreed per org; unused features disabled |
| Repositories | `azuredevops_git_repository` | Created `Clean` with `main`; or `Import` for brownfield moves |
| Branch policies on `main` | `azuredevops_branch_policy_min_reviewers`, `_comment_resolution`, `_work_item_linking`, `_merge_types`, `_build_validation` | 2 reviewers (1 for small teams), last pusher cannot approve, reset votes on push, squash only, PR build required |
| Repository policies | `azuredevops_repository_policy_check_credentials` | Block pushes that contain credentials |
| Environments | `azuredevops_environment` per stack and stage | `tf-<stack>-<env>` and `app-<name>-<env>` |
| Checks | `azuredevops_check_branch_control`, `_approval`, `_exclusive_lock`, `_required_template` | Prod: main only, 2 approvers from a group, requester cannot approve, exclusive lock, must extend the central template |
| Service connections | `azuredevops_serviceendpoint_azurerm` (`WorkloadIdentityFederation`) + `azurerm_user_assigned_identity` + `azurerm_federated_identity_credential` | No secrets; one identity per environment and purpose (plan vs apply) |
| Variable groups | `azuredevops_variable_group` with `key_vault` | Secrets stay in Key Vault; the group only links them |
| Teams and areas | `azuredevops_team`, `azuredevops_area` | One area per team, set as the team default |

Iterations (sprints) have no Terraform resource in the provider: create them with the Azure DevOps
MCP server (`ado-boards-planning`) or `az boards iteration project create`.

## Authenticating the stack

Run it from a pipeline, never a laptop. The `azuredevops` provider supports OIDC with the same
service-connection pattern as azurerm:

- `AZDO_ORG_SERVICE_URL=https://dev.azure.com/<org>`, `ARM_USE_OIDC=true`, `ARM_CLIENT_ID`,
  `ARM_TENANT_ID`, and `ARM_OIDC_AZURE_SERVICE_CONNECTION_ID` (or `ARM_ADO_PIPELINE_SERVICE_CONNECTION_ID`)
  with `SYSTEM_ACCESSTOKEN: $(System.AccessToken)` mapped into the step.
- The identity behind that service connection must be **added to the Azure DevOps organization**
  (as a service principal user) with rights to manage the projects it owns. Keep this identity
  separate from the identities the projects themselves use to deploy to Azure.
- A PAT (`AZDO_PERSONAL_ACCESS_TOKEN`) works but is a long-lived secret: only for a one-off
  bootstrap, then revoke it.

## Greenfield: onboard a team

1. Copy `project.auto.tfvars` to `projects/<project>.auto.tfvars` (or a module call per project)
   and fill in repositories, environments, approver groups and the Azure subscriptions per
   environment (from subscription vending, see `terraform-platform:azure-landing-zone`).
2. Open a PR. The plan must show only the new project's resources.
3. After apply, give the team: project URL, repository URLs, environment names, and the service
   connection names to reference in their pipelines.

## Brownfield: codify an existing project

1. **Inventory** with the Azure DevOps MCP server (read-only) or CLI: repositories, branch
   policies, environments and their checks, service connections (and their auth scheme),
   variable groups, teams. Flag every service connection that uses a **secret** or certificate:
   these move to workload identity federation (Azure DevOps can convert an existing ARM
   service connection in place; the stack then imports it).
2. **Import** each object with `import` blocks (see `terraform-platform:terraform-brownfield-import`
   for the method and the zero-diff gate). Resource import IDs are documented per resource in the
   provider docs; most are `<project id>/<object id>` or the object's ID.
3. **Tighten in separate PRs** after the zero-diff import: add missing policies and checks one
   kind at a time, announcing each change to the team (a new required reviewer blocks PRs).
4. Remove manual admin rights: Project Administrators should be a small group; day-to-day
   changes go through this stack.

## Rules

- Approvers are **groups**, not individuals (`approvers` takes group origin IDs too).
- Production environments always carry branch control on `refs/heads/main` **and** the required
  template check: a pipeline that does not extend the central template cannot deploy.
- Never set `allow_access = true` on a variable group that links production secrets; authorize
  pipelines explicitly with `azuredevops_pipeline_authorization`.
- Service connections are scoped to one subscription (or resource group) and one environment.
- Federated credentials take `issuer` and `subject` **from the service connection**
  (`workload_identity_federation_issuer` / `_subject`), never hand-built strings. New connections
  use the Microsoft Entra issuer; the older `https://vstoken.dev.azure.com` issuer is deprecated
  (retirement 1 July 2027), so convert brownfield connections that still use it.
- Changing `name` on a project or repository renames it; changing `project_id` or `init_type`
  recreates it. Read the plan.

## Review checklist

- [ ] Stack applied by a pipeline with OIDC; no PAT stored anywhere
- [ ] `main` protected by reviewers, comment resolution, work item linking, squash merge and PR build
- [ ] Credential check enabled on all repositories
- [ ] Every production environment has branch control, approvals (group, requester cannot approve), exclusive lock and required template
- [ ] All Azure service connections use workload identity federation, one per environment and purpose
- [ ] Secrets only in Key Vault; variable groups link, never store, them
