# Subscription vending: one application landing zone per YAML file in ./landing-zones.
# Application teams add a file by PR; the platform team reviews the plan and approves the apply.

terraform {
  required_version = ">= 1.9, < 2.0"

  required_providers {
    azapi = {
      source  = "Azure/azapi"
      version = "~> 2.12"
    }
  }

  backend "azurerm" {
    use_azuread_auth = true
  }
}

# Keep provider registration on: new subscriptions need it (see the module README).
provider "azapi" {}

variable "billing_scope" {
  type        = string
  description = "EA enrollment account, MCA invoice section or MPA customer billing scope ID."
}

variable "hub_vnet_ids" {
  type        = map(string)
  description = "Hub virtual network resource ID per region, from the connectivity stack."
}

locals {
  allowed_management_groups = ["corp", "online", "sandbox"]

  landing_zones = {
    for f in fileset("${path.module}/landing-zones", "*.yaml") :
    trimsuffix(f, ".yaml") => yamldecode(file("${path.module}/landing-zones/${f}"))
  }
}

module "landing_zone" {
  source   = "Azure/avm-ptn-alz-sub-vending/azure"
  version  = "0.4.0"
  for_each = local.landing_zones

  location = each.value.location

  # Subscription
  subscription_alias_enabled                        = true
  subscription_alias_name                           = each.key
  subscription_display_name                         = each.key
  subscription_billing_scope                        = var.billing_scope
  subscription_workload                             = each.value.environment == "prod" ? "Production" : "DevTest"
  subscription_management_group_association_enabled = true
  subscription_management_group_id                  = each.value.management_group
  subscription_register_resource_providers_enabled  = true
  subscription_tags = {
    owner               = each.value.owner
    cost-center         = each.value.cost_center
    environment         = each.value.environment
    data-classification = each.value.data_classification
    vended-by           = "platform-subscription-vending"
  }

  # Resource groups
  resource_group_creation_enabled = true
  resource_groups = merge(
    {
      network  = { name = "rg-network-${each.key}", location = each.value.location }
      identity = { name = "rg-identity-${each.key}", location = each.value.location }
      # Create it so the subscription can be cancelled cleanly later.
      nwrg = { name = "NetworkWatcherRG", location = each.value.location }
    },
    { for k, rg in try(each.value.resource_groups, {}) : k => { name = rg, location = each.value.location } }
  )

  # Spoke network peered to the regional hub
  virtual_network_enabled = true
  virtual_networks = {
    spoke = {
      name                    = "vnet-${each.key}"
      resource_group_key      = "network"
      address_space           = each.value.address_space
      hub_network_resource_id = var.hub_vnet_ids[each.value.location]
      hub_peering_enabled     = true
      # Set to false if the hub has no VPN/ExpressRoute gateway.
      hub_peering_options_tohub = { use_remote_gateways = try(each.value.hub_has_gateway, true) }
    }
  }

  # Deployment identities: plan (Reader) and apply (Contributor), federated credentials only.
  umi_enabled = true
  user_managed_identities = {
    plan = {
      name               = "id-${each.key}-plan"
      resource_group_key = "identity"
      role_assignments = {
        reader = { definition = "Reader", relative_scope = "" }
      }
      federated_credentials_github = try(each.value.github, null) == null ? {} : {
        plan = {
          organization = each.value.github.organization
          repository   = each.value.github.repository
          entity       = "environment"
          value        = "${each.value.environment}-plan"
        }
      }
      federated_credentials_advanced = try(each.value.azure_devops, null) == null ? {} : {
        ado-plan = {
          name               = "ado-plan"
          issuer_url         = each.value.azure_devops.plan.issuer
          subject_identifier = each.value.azure_devops.plan.subject
        }
      }
    }
    apply = {
      name               = "id-${each.key}-apply"
      resource_group_key = "identity"
      role_assignments = {
        contributor = { definition = "Contributor", relative_scope = "" }
      }
      federated_credentials_github = try(each.value.github, null) == null ? {} : {
        apply = {
          organization = each.value.github.organization
          repository   = each.value.github.repository
          entity       = "environment"
          value        = each.value.environment
        }
      }
      federated_credentials_advanced = try(each.value.azure_devops, null) == null ? {} : {
        ado-apply = {
          name               = "ado-apply"
          issuer_url         = each.value.azure_devops.apply.issuer
          subject_identifier = each.value.azure_devops.apply.subject
        }
      }
    }
  }

  # Budget with alerts to the owners
  budget_enabled = true
  budgets = {
    monthly = {
      name              = "budget-${each.key}"
      amount            = each.value.monthly_budget
      time_grain        = "Monthly"
      time_period_start = "${each.value.budget_start_month}-01T00:00:00Z" # first day of a month
      time_period_end   = "2035-12-31T23:59:59Z"
      notifications = {
        actual80 = {
          enabled        = true
          operator       = "GreaterThan"
          threshold      = 80
          threshold_type = "Actual"
          contact_emails = [each.value.owner]
        }
        forecast100 = {
          enabled        = true
          operator       = "GreaterThan"
          threshold      = 100
          threshold_type = "Forecasted"
          contact_emails = [each.value.owner]
        }
      }
    }
  }
}

# Guard rails on the requests themselves: fail the plan, not the apply.
check "landing_zone_requests" {
  assert {
    condition     = alltrue([for k, v in local.landing_zones : contains(local.allowed_management_groups, v.management_group)])
    error_message = "management_group must be one of: ${join(", ", local.allowed_management_groups)}."
  }
  assert {
    condition     = alltrue([for k, v in local.landing_zones : can(regex("^[a-z0-9]+-(dev|test|prod)$", k))])
    error_message = "Landing zone file names must be <app>-<dev|test|prod>.yaml."
  }
}

output "landing_zones" {
  value = {
    for k, m in module.landing_zone : k => {
      subscription_id = m.subscription_id
      plan_client_id  = m.umi_client_ids["plan"]
      apply_client_id = m.umi_client_ids["apply"]
    }
  }
}
