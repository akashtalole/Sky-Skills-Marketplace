# Import blocks for a brownfield stack (Terraform 1.5+; for_each needs 1.7+).
# Imports are planned and applied like any other change, so they go through the pipeline.
# Delete this file in a follow-up PR once the imports are in state.

# --- Single resource -------------------------------------------------------------------
import {
  to = azurerm_resource_group.app
  id = "/subscriptions/${var.subscription_id}/resourceGroups/rg-app-prod-weu-001"
}

# --- Many resources of one type: one map drives both the resource and the import --------
locals {
  # key = stable Terraform key, value = existing Azure name
  storage_accounts = {
    logs   = "stapplogsprodweu001"
    assets = "stappassetsprodweu001"
  }
}

import {
  for_each = local.storage_accounts
  to       = azurerm_storage_account.this[each.key]
  id       = "/subscriptions/${var.subscription_id}/resourceGroups/rg-app-prod-weu-001/providers/Microsoft.Storage/storageAccounts/${each.value}"
}

resource "azurerm_storage_account" "this" {
  for_each = local.storage_accounts

  name                            = each.value
  resource_group_name             = azurerm_resource_group.app.name
  location                        = azurerm_resource_group.app.location
  account_tier                    = "Standard"
  account_replication_type        = "ZRS"
  min_tls_version                 = "TLS1_2"
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false

  tags = local.tags
}

# --- Into an Azure Verified Module ------------------------------------------------------
# Import to the address inside the module. Check the module source for the exact address.
# import {
#   to = module.vnet.azurerm_virtual_network.this
#   id = "/subscriptions/${var.subscription_id}/resourceGroups/rg-net-prod-weu-001/providers/Microsoft.Network/virtualNetworks/vnet-app-prod-weu-001"
# }

# --- azapi: the ID carries the API version ----------------------------------------------
# import {
#   to = azapi_resource.example
#   id = "/subscriptions/<sub>/resourceGroups/<rg>/providers/Microsoft.Example/things/<name>?api-version=2024-01-01"
# }

# --- Give a resource back without destroying it ----------------------------------------
# removed {
#   from = azurerm_storage_account.this["assets"]
#   lifecycle {
#     destroy = false
#   }
# }
