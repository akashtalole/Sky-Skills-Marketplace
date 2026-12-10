---
name: terraform-azure-standards
description: Enterprise standards for Terraform on Azure. Use when creating or reviewing Terraform for Azure - repository layout, version pinning, the azurerm backend with Microsoft Entra ID auth, provider configuration, naming, tagging, Azure Verified Modules, variables, secrets handling, refactoring with moved blocks, and the lint/test gates every change must pass.
license: Apache-2.0
metadata:
  owner: Platform Engineering
  version: "1.0"
---

# Terraform on Azure: enterprise standards

Apply these rules whenever you write, generate or review Terraform that targets Azure. When the
repository already follows a different documented convention, follow the repository and point out
the difference instead of rewriting it.

## 1. Repository layout

Use one root module per deployable unit and environment-specific variable files. Never copy a root
module per environment.

```text
infra/
  modules/                  # local modules, only when no Azure Verified Module fits
  stacks/
    platform-network/       # one root module = one state file per environment
      main.tf
      variables.tf
      outputs.tf
      versions.tf           # templates/versions.tf
      providers.tf          # templates/providers.tf
      backend.tf            # templates/backend.tf (partial configuration)
      env/
        dev.tfvars
        test.tfvars
        prod.tfvars
      tests/
        plan.tftest.hcl
  .tflint.hcl               # templates/.tflint.hcl
```

- One state file per stack **per environment**. The state key is `<stack>/<env>.tfstate`.
- A stack owns a cohesive set of resources with the same lifecycle and blast radius (network,
  shared services, one application). Split a stack when plans routinely exceed ~200 resources or
  when two teams need to change it independently.
- Cross-stack values flow through `terraform_remote_state` reads of **outputs only**, or better,
  through data sources that look up the resource by name/ID.

## 2. Versions

Start from [templates/versions.tf](templates/versions.tf).

- `required_version` pins a minimum and excludes the next major: `">= 1.11, < 2.0"`.
- Every provider has a pessimistic constraint on the major version (`azurerm ~> 5.0`, `azapi ~> 2.0`).
  Upgrading a major version is its own pull request that follows the provider's upgrade guide.
- Commit `.terraform.lock.hcl`. Generate hashes for every platform the pipelines and developers use:
  `terraform providers lock -platform=linux_amd64 -platform=darwin_arm64 -platform=windows_amd64`.
- Pin module versions exactly (`version = "0.4.2"`), never a range, so a plan only changes when a
  pull request changes it.

## 3. State backend

Use [templates/backend.tf](templates/backend.tf): an Azure Storage backend that authenticates with
Microsoft Entra ID, never with storage account keys or SAS tokens.

- `use_azuread_auth = true` and the identity holds **Storage Blob Data Contributor** on the state
  container only (not the account, not the subscription).
- The storage account: `shared_access_key_enabled = false`, `public_network_access_enabled = false`
  or a firewall that allows only the build agents, blob versioning and soft delete on, a
  `CanNotDelete` lock, and diagnostic logs to Log Analytics.
- One container per environment class (`nonprod`, `prod`) so production state can have its own
  RBAC and private endpoint.
- Pass the backend values at `terraform init -backend-config=...` time; never hard-code a key.

## 4. Providers and authentication

Use [templates/providers.tf](templates/providers.tf).

- Never put credentials in Terraform files or `tfvars`. Locally use `az login`; in pipelines use
  workload identity federation (see `terraform-ado-pipeline` and `terraform-github-pipeline`).
- Set `storage_use_azuread = true` so the provider uses Entra ID for data-plane storage calls.
- Set `subscription_id` explicitly from a variable so a plan can never fall back to whatever
  subscription the Azure CLI has selected.
- Keep `resource_provider_registrations = "none"` (the azurerm 5.x default) and register resource
  providers in the subscription vending stack; pipeline identities should not hold that permission.
- Aliased providers for other subscriptions are declared in the root module and passed to modules
  with `providers = { azurerm.hub = azurerm.hub }`.

## 5. Modules: Azure Verified Modules first

1. Look for an **Azure Verified Module** (AVM) first: resource modules are named
   `Azure/avm-res-<provider>-<type>/azurerm`, pattern modules `Azure/avm-ptn-<name>/azurerm`.
   Use the Terraform MCP server or the registry to find the latest version and its inputs.
2. If an AVM exists but lacks a feature, contribute upstream or wrap it; do not fork it silently.
3. Write a local module only when nothing fits. Local modules follow the AVM interface conventions:
   `name`, `location`, `resource_group_name`, `tags`, `lock`, `role_assignments`,
   `diagnostic_settings`, `private_endpoints`, `managed_identities`.

## 6. Naming and tagging

- Names follow the Cloud Adoption Framework abbreviations: `<abbr>-<workload>-<env>-<region>-<nnn>`,
  for example `rg-payments-prod-weu-001`, `kv-payments-prod-weu-001`. Storage accounts and other
  globally unique, hyphen-free names use `st<workload><env><region><nnn>`.
- Compute names in `locals`, never inline, and keep the abbreviation table in one place.
- Required tags on every resource that supports them: `workload`, `environment`, `owner`,
  `cost-center`, `data-classification`, `managed-by = "terraform"`, `repo`. Merge them in one place:
  `tags = merge(var.tags, local.required_tags)`.
- Azure Policy, not Terraform, is the enforcement point: the landing zone denies resources without
  the required tags. Terraform just makes compliance the default.

## 7. Variables and outputs

- Every variable has `type`, `description` and, where values are constrained, a `validation` block.
  Use `optional()` attributes in object types instead of many loosely related variables.
- No defaults for values that differ per environment (SKU, capacity, address spaces).
- Mark secrets `sensitive = true`. Prefer `ephemeral = true` variables and write-only arguments
  (`*_wo`, Terraform 1.11+) so secrets never reach the plan or the state file.
- Outputs expose IDs and names other stacks need. Never output secrets.

## 8. Secrets and data

- Generate secrets inside Azure (Key Vault, managed identities, Entra ID) instead of in Terraform.
  When Terraform must create one, use an ephemeral resource and a write-only argument.
- Data-bearing resources (Key Vault, storage, databases) get `lifecycle { prevent_destroy = true }`
  in production and a management lock.
- Turn off local auth: `local_authentication_enabled = false`, `shared_access_key_enabled = false`,
  `public_network_access_enabled = false` where the service supports private endpoints.

## 9. Refactoring safely

- Renaming or moving a resource into a module: add a `moved` block in the same pull request.
  Never use `terraform state mv` in a pipeline.
- Removing a resource from Terraform without destroying it: use a `removed` block with
  `lifecycle { destroy = false }`.
- A refactor pull request must produce a plan with **0 to add, 0 to change, 0 to destroy**.

## 10. Quality gates (every pull request)

| Gate | Command | Fails on |
|:--|:--|:--|
| Format | `terraform fmt -check -recursive` | any diff |
| Validate | `terraform init -backend=false && terraform validate` | any error |
| Lint | `tflint --init && tflint --recursive` (config: [templates/.tflint.hcl](templates/.tflint.hcl)) | errors |
| Security | `checkov -d . --framework terraform` or `trivy config .` | high and critical findings not suppressed with a justification |
| Test | `terraform test` | failing `run` blocks |
| Plan | `terraform plan -out=tfplan` per environment | errors; destroys need an explicit label on the PR |

Suppressions are inline and explain why: `#checkov:skip=CKV_AZURE_35:Private endpoint only, see ADR-012`.

## Review checklist

When reviewing Terraform, report findings in this order and quote the file and line:

1. Destroys or replacements in the plan (`-/+`, `forces replacement`), especially of data stores.
2. Credentials, keys, SAS tokens or secrets in code, variables, outputs or state.
3. Public network exposure, local auth enabled, missing encryption or diagnostics.
4. Unpinned providers or modules, missing lock file changes.
5. Naming, tagging and variable hygiene.
