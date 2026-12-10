# Azure DevOps project as code: project, repos, policies, environments + checks,
# workload identity service connections, Key Vault-linked variable groups, teams.
# One stack per project. Apply from a pipeline with OIDC (see SKILL.md).

terraform {
  required_version = ">= 1.11, < 2.0"

  required_providers {
    azuredevops = {
      source  = "microsoft/azuredevops"
      version = "~> 1.16"
    }
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.0"
    }
  }

  backend "azurerm" {
    use_azuread_auth = true
  }
}

provider "azuredevops" {
  # org_service_url from AZDO_ORG_SERVICE_URL; use_oidc and client/tenant from ARM_* variables.
  use_oidc = true
}

provider "azurerm" {
  features {}
  subscription_id     = var.identity_subscription_id
  storage_use_azuread = true
}

# ---------------------------------------------------------------- variables

variable "project" {
  type = object({
    name               = string
    description        = string
    work_item_template = optional(string, "Agile")
  })
}

variable "repositories" {
  type = map(object({
    pr_build_yaml = optional(string, "azure-pipelines.yml") # PR validation pipeline in the repo
    import_url    = optional(string)                       # brownfield: import from another Git host
  }))
}

variable "min_reviewers" {
  type    = number
  default = 2
}

variable "environments" {
  description = "Deployment targets. Key = environment name in Azure DevOps."
  type = map(object({
    subscription_id   = string
    subscription_name = string
    approver_group    = optional(string)    # Azure DevOps group name; null = no approval (dev)
    production        = optional(bool, false)
    key_vault_name    = optional(string)    # link secrets from this vault as a variable group
  }))
}

variable "teams" {
  type    = map(object({ description = string }))
  default = {}
}

variable "templates_repository" {
  description = "Central pipeline templates, enforced by the required-template check."
  type = object({
    name          = string # "<project>/<repo>"
    ref           = string # "refs/heads/main" or a release tag ref
    template_path = string # "pipelines/extends/secure-pipeline.yml"
  })
}

variable "tenant_id" { type = string }
variable "identity_subscription_id" { type = string }
variable "identity_resource_group_name" { type = string }
variable "location" { type = string }

# ---------------------------------------------------------------- project

resource "azuredevops_project" "this" {
  name               = var.project.name
  description        = var.project.description
  visibility         = "private"
  version_control    = "Git"
  work_item_template = var.project.work_item_template

  features = {
    boards       = "enabled"
    repositories = "enabled"
    pipelines    = "enabled"
    testplans    = "disabled"
    artifacts    = "enabled"
  }
}

# ---------------------------------------------------------------- repositories

resource "azuredevops_git_repository" "this" {
  for_each   = var.repositories
  project_id = azuredevops_project.this.id
  name       = each.key

  initialization {
    init_type   = each.value.import_url == null ? "Clean" : "Import"
    source_type = each.value.import_url == null ? null : "Git"
    source_url  = each.value.import_url
  }

  lifecycle {
    ignore_changes = [initialization] # only used at creation
  }
}

resource "azuredevops_build_definition" "pr" {
  for_each   = var.repositories
  project_id = azuredevops_project.this.id
  name       = "${each.key}-pr"
  path       = "\\${each.key}"

  ci_trigger {
    use_yaml = true
  }

  repository {
    repo_type   = "TfsGit"
    repo_id     = azuredevops_git_repository.this[each.key].id
    branch_name = azuredevops_git_repository.this[each.key].default_branch
    yml_path    = each.value.pr_build_yaml
  }
}

# ---------------------------------------------------------------- branch policies on main

resource "azuredevops_branch_policy_min_reviewers" "main" {
  for_each   = var.repositories
  project_id = azuredevops_project.this.id
  enabled    = true
  blocking   = true

  settings {
    reviewer_count                         = var.min_reviewers
    submitter_can_vote                     = false
    last_pusher_cannot_approve             = true
    allow_completion_with_rejects_or_waits = false
    on_push_reset_approved_votes           = true

    scope {
      repository_id  = azuredevops_git_repository.this[each.key].id
      repository_ref = "refs/heads/main"
      match_type     = "Exact"
    }
  }
}

resource "azuredevops_branch_policy_comment_resolution" "main" {
  for_each   = var.repositories
  project_id = azuredevops_project.this.id
  enabled    = true
  blocking   = true

  settings {
    scope {
      repository_id  = azuredevops_git_repository.this[each.key].id
      repository_ref = "refs/heads/main"
      match_type     = "Exact"
    }
  }
}

resource "azuredevops_branch_policy_work_item_linking" "main" {
  for_each   = var.repositories
  project_id = azuredevops_project.this.id
  enabled    = true
  blocking   = true

  settings {
    scope {
      repository_id  = azuredevops_git_repository.this[each.key].id
      repository_ref = "refs/heads/main"
      match_type     = "Exact"
    }
  }
}

resource "azuredevops_branch_policy_merge_types" "main" {
  for_each   = var.repositories
  project_id = azuredevops_project.this.id
  enabled    = true
  blocking   = true

  settings {
    allow_squash                  = true
    allow_rebase_and_fast_forward = false
    allow_basic_no_fast_forward   = false
    allow_rebase_with_merge       = false

    scope {
      repository_id  = azuredevops_git_repository.this[each.key].id
      repository_ref = "refs/heads/main"
      match_type     = "Exact"
    }
  }
}

resource "azuredevops_branch_policy_build_validation" "main" {
  for_each   = var.repositories
  project_id = azuredevops_project.this.id
  enabled    = true
  blocking   = true

  settings {
    display_name        = "PR build"
    build_definition_id = azuredevops_build_definition.pr[each.key].id
    valid_duration      = 720

    scope {
      repository_id  = azuredevops_git_repository.this[each.key].id
      repository_ref = "refs/heads/main"
      match_type     = "Exact"
    }
  }
}

resource "azuredevops_repository_policy_check_credentials" "all" {
  project_id = azuredevops_project.this.id
  enabled    = true
  blocking   = true
}

# ---------------------------------------------------------------- identities and service connections

resource "azurerm_user_assigned_identity" "deploy" {
  for_each            = var.environments
  name                = "id-ado-${lower(replace(var.project.name, " ", "-"))}-${each.key}"
  resource_group_name = var.identity_resource_group_name
  location            = var.location
}

resource "azuredevops_serviceendpoint_azurerm" "env" {
  for_each                               = var.environments
  project_id                             = azuredevops_project.this.id
  service_endpoint_name                  = "sc-${each.key}"
  description                            = "Managed by Terraform. Workload identity federation, ${each.key} only."
  service_endpoint_authentication_scheme = "WorkloadIdentityFederation"
  azurerm_spn_tenantid                   = var.tenant_id
  azurerm_subscription_id                = each.value.subscription_id
  azurerm_subscription_name              = each.value.subscription_name

  credentials {
    serviceprincipalid = azurerm_user_assigned_identity.deploy[each.key].client_id
  }
}

resource "azurerm_federated_identity_credential" "env" {
  for_each                  = var.environments
  name                      = "ado-${lower(replace(var.project.name, " ", "-"))}-${each.key}"
  user_assigned_identity_id = azurerm_user_assigned_identity.deploy[each.key].id
  audience                  = ["api://AzureADTokenExchange"]
  issuer                    = azuredevops_serviceendpoint_azurerm.env[each.key].workload_identity_federation_issuer
  subject                   = azuredevops_serviceendpoint_azurerm.env[each.key].workload_identity_federation_subject
}

# Role assignments for the deploy identities live with the landing zone (subscription vending),
# not here: this stack only proves who the pipeline is, not what it may change.

# ---------------------------------------------------------------- environments and checks

resource "azuredevops_environment" "env" {
  for_each    = var.environments
  project_id  = azuredevops_project.this.id
  name        = each.key
  description = "Managed by Terraform"
}

data "azuredevops_group" "approvers" {
  for_each   = { for k, v in var.environments : k => v if v.approver_group != null }
  project_id = azuredevops_project.this.id
  name       = each.value.approver_group
}

resource "azuredevops_check_approval" "env" {
  for_each             = data.azuredevops_group.approvers
  project_id           = azuredevops_project.this.id
  target_resource_id   = azuredevops_environment.env[each.key].id
  target_resource_type = "environment"

  approvers                  = [each.value.origin_id]
  minimum_required_approvers = var.environments[each.key].production ? 2 : 1
  requester_can_approve      = false
  instructions               = "Review the Terraform plan or release notes attached to the run before approving."
  timeout                    = 4320 # 3 days
}

resource "azuredevops_check_branch_control" "env" {
  for_each                         = { for k, v in var.environments : k => v if v.production }
  project_id                       = azuredevops_project.this.id
  display_name                     = "main only"
  target_resource_id               = azuredevops_environment.env[each.key].id
  target_resource_type             = "environment"
  allowed_branches                 = "refs/heads/main"
  verify_branch_protection         = true
  ignore_unknown_protection_status = false
}

resource "azuredevops_check_exclusive_lock" "env" {
  for_each             = var.environments
  project_id           = azuredevops_project.this.id
  target_resource_id   = azuredevops_environment.env[each.key].id
  target_resource_type = "environment"
  timeout              = 43200
}

resource "azuredevops_check_required_template" "env" {
  for_each             = { for k, v in var.environments : k => v if v.production }
  project_id           = azuredevops_project.this.id
  target_resource_id   = azuredevops_environment.env[each.key].id
  target_resource_type = "environment"

  required_template {
    repository_type = "azuregit"
    repository_name = var.templates_repository.name
    repository_ref  = var.templates_repository.ref
    template_path   = var.templates_repository.template_path
  }
}

# The production service connection gets the same template and branch protection.
resource "azuredevops_check_required_template" "sc" {
  for_each             = { for k, v in var.environments : k => v if v.production }
  project_id           = azuredevops_project.this.id
  target_resource_id   = azuredevops_serviceendpoint_azurerm.env[each.key].id
  target_resource_type = "endpoint"

  required_template {
    repository_type = "azuregit"
    repository_name = var.templates_repository.name
    repository_ref  = var.templates_repository.ref
    template_path   = var.templates_repository.template_path
  }
}

# ---------------------------------------------------------------- variable groups linked to Key Vault

resource "azuredevops_variable_group" "kv" {
  for_each     = { for k, v in var.environments : k => v if v.key_vault_name != null }
  project_id   = azuredevops_project.this.id
  name         = "kv-${each.key}"
  description  = "Secrets linked from Key Vault ${each.value.key_vault_name}. Managed by Terraform."
  allow_access = false

  key_vault {
    name                = each.value.key_vault_name
    service_endpoint_id = azuredevops_serviceendpoint_azurerm.env[each.key].id
  }

  # Name the secrets to expose; values are read from Key Vault at run time.
  variable {
    name = "app-database-connection"
  }
}

# ---------------------------------------------------------------- teams and areas

resource "azuredevops_area" "team" {
  for_each   = var.teams
  project_id = azuredevops_project.this.id
  name       = each.key
}

resource "azuredevops_team" "this" {
  for_each    = var.teams
  project_id  = azuredevops_project.this.id
  name        = each.key
  description = each.value.description

  area {
    path             = azuredevops_area.team[each.key].path
    include_children = true
    is_default       = true
  }
}

# ---------------------------------------------------------------- outputs

output "project_id" {
  value = azuredevops_project.this.id
}

output "repositories" {
  value = { for k, r in azuredevops_git_repository.this : k => r.web_url }
}

output "service_connections" {
  value = { for k, s in azuredevops_serviceendpoint_azurerm.env : k => s.service_endpoint_name }
}
