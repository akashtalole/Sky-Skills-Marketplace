# Platform landing zone core: management groups, policy and RBAC from the ALZ library,
# plus the management resources (Log Analytics, data collection rules, AMA identity).
# Prefer the Azure Landing Zones IaC Accelerator, which bootstraps this together with
# connectivity, state, identities and pipelines. This file shows the essential wiring.

terraform {
  required_version = ">= 1.9, < 2.0"

  required_providers {
    alz = {
      source  = "Azure/alz"
      version = "~> 0.22"
    }
    azapi = {
      source  = "Azure/azapi"
      version = "~> 2.12"
    }
    # avm-ptn-alz-management requires azurerm ~> 4.35. Raise this when the module allows 5.x.
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.35"
    }
  }

  backend "azurerm" {
    use_azuread_auth = true
    # storage_account_name, container_name, key, resource_group_name: -backend-config at init
  }
}

provider "alz" {
  library_overwrite_enabled = true
  library_references = [
    {
      # Pin to a release of https://github.com/Azure/Azure-Landing-Zones-Library and upgrade by PR.
      path = "platform/alz"
      ref  = "2026.04.2"
    },
    {
      # Your overrides: archetype overrides, extra policy definitions, architecture with your
      # management group names (e.g. lib/architecture_definitions/contoso.alz_architecture_definition.yaml)
      custom_url = "${path.root}/lib"
    }
  ]
}

provider "azurerm" {
  features {}
  subscription_id     = var.management_subscription_id
  storage_use_azuread = true
}

provider "azapi" {}

data "azapi_client_config" "current" {}

variable "management_subscription_id" {
  type        = string
  description = "Subscription that hosts Log Analytics and other management resources."
}

variable "location" {
  type    = string
  default = "westeurope"
}

variable "architecture_name" {
  type        = string
  default     = "alz"
  description = "Name of the architecture definition: 'alz' or your own in lib/."
}

locals {
  management_rg     = "rg-management-${var.location}"
  law_name          = "law-management-${var.location}"
  automation_name   = "aa-management-${var.location}"
  ama_identity_name = "uami-ama" # the management module's default name for the AMA identity
  management_sub    = var.management_subscription_id
}

module "management" {
  source  = "Azure/avm-ptn-alz-management/azurerm"
  version = "0.10.0"

  location                     = var.location
  resource_group_name          = local.management_rg
  log_analytics_workspace_name = local.law_name
  automation_account_name      = local.automation_name
  # Defaults create the data collection rules and the AMA managed identity the policies need.
}

module "alz" {
  source  = "Azure/avm-ptn-alz/azurerm"
  version = "0.24.0"

  architecture_name  = var.architecture_name
  location           = var.location
  parent_resource_id = data.azapi_client_config.current.tenant_id # use your intermediate root's parent

  # Policy parameters that point at management resources.
  policy_default_values = {
    log_analytics_workspace_id                  = jsonencode({ value = provider::azapi::resource_group_resource_id(local.management_sub, local.management_rg, "Microsoft.OperationalInsights/workspaces", [local.law_name]) })
    ama_user_assigned_managed_identity_name     = jsonencode({ value = local.ama_identity_name })
    ama_user_assigned_managed_identity_id       = jsonencode({ value = provider::azapi::resource_group_resource_id(local.management_sub, local.management_rg, "Microsoft.ManagedIdentity/userAssignedIdentities", [local.ama_identity_name]) })
    ama_change_tracking_data_collection_rule_id = jsonencode({ value = provider::azapi::resource_group_resource_id(local.management_sub, local.management_rg, "Microsoft.Insights/dataCollectionRules", ["dcr-change-tracking"]) })
    ama_vm_insights_data_collection_rule_id     = jsonencode({ value = provider::azapi::resource_group_resource_id(local.management_sub, local.management_rg, "Microsoft.Insights/dataCollectionRules", ["dcr-vm-insights"]) })
    ama_mdfc_sql_data_collection_rule_id        = jsonencode({ value = provider::azapi::resource_group_resource_id(local.management_sub, local.management_rg, "Microsoft.Insights/dataCollectionRules", ["dcr-defender-sql"]) })
  }

  # Start risky assignments in audit mode; enforce once compliance is understood.
  policy_assignments_to_modify = {
    connectivity = {
      policy_assignments = {
        Enable-DDoS-VNET = { enforcement_mode = "DoNotEnforce" } # no DDoS plan yet
      }
    }
  }

  # Place existing subscriptions (brownfield) into the new hierarchy, in waves.
  # subscription_placement = {
  #   identity = { subscription_id = "<id>", management_group_name = "identity" }
  # }

  policy_assignments_dependencies = [
    module.management.data_collection_rule_ids,
    module.management.resource_id,
    module.management.user_assigned_identity_ids,
  ]
}
