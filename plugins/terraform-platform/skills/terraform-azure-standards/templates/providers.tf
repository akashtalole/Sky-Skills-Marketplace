provider "azurerm" {
  subscription_id = var.subscription_id

  # Use Microsoft Entra ID for storage data-plane calls instead of account keys.
  storage_use_azuread = true

  # azurerm 5.x defaults to "none". Say so explicitly: the pipeline identity cannot
  # register resource providers in a governed subscription. Register them once in the
  # subscription vending stack instead.
  resource_provider_registrations = "none"

  features {
    key_vault {
      purge_soft_delete_on_destroy    = false
      recover_soft_deleted_key_vaults = true
    }
    resource_group {
      prevent_deletion_if_contains_resources = true
    }
  }
}

provider "azapi" {
  subscription_id = var.subscription_id
}

variable "subscription_id" {
  type        = string
  description = "Subscription this stack deploys into."

  validation {
    condition     = can(regex("^[0-9a-fA-F-]{36}$", var.subscription_id))
    error_message = "subscription_id must be a subscription GUID."
  }
}
