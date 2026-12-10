# Azure IaC controls (azurerm 5.x argument names)

Secure values for common resources. Check the provider documentation for the exact version in
use: argument names change between major versions (for example, Key Vault
`enable_rbac_authorization` became `rbac_authorization_enabled`).

## Storage account (`azurerm_storage_account`)

| Argument | Secure value | Why |
|:--|:--|:--|
| `public_network_access` | `"Disabled"` (private endpoints) or `"Enabled"` with `network_rules { default_action = "Deny" }` | Default is `Enabled` |
| `shared_access_key_enabled` | `false` | Forces Entra ID auth; keys are long-lived secrets |
| `allow_nested_items_to_be_public` | `false` | No anonymous blob access |
| `min_tls_version` | `"TLS1_2"` | |
| `https_traffic_only_enabled` | `true` | |
| `infrastructure_encryption_enabled` | `true` for restricted data | Double encryption |
| `cross_tenant_replication_enabled` | `false` | |
| `default_to_oauth_authentication` | `true` | Portal uses Entra ID |
| `local_user_enabled` / `sftp_enabled` | `false` unless needed | Local users are separate credentials |
| `allowed_copy_scope` | `"PrivateLink"` or `"AAD"` | Limits exfiltration by copy |

## Key Vault (`azurerm_key_vault`)

| Argument | Secure value |
|:--|:--|
| `rbac_authorization_enabled` | `true` (no access policies) |
| `purge_protection_enabled` | `true` in production |
| `soft_delete_retention_days` | 90 |
| `public_network_access_enabled` | `false`, or `network_acls { default_action = "Deny" }` |

## Azure SQL (`azurerm_mssql_server`)

| Argument | Secure value |
|:--|:--|
| `azuread_administrator { azuread_authentication_only = true }` | Entra-only auth, no SQL logins |
| `public_network_access_enabled` | `false` |
| `minimum_tls_version` | `"1.2"` |
| `identity` | System- or user-assigned identity for outbound access (CMK, auditing) |

Also: auditing to Log Analytics, Microsoft Defender for SQL on.

## App Service (`azurerm_linux_web_app` / `azurerm_windows_web_app`)

| Argument | Secure value |
|:--|:--|
| `https_only` | `true` |
| `public_network_access_enabled` | `false` when fronted by Front Door / App Gateway with private endpoint |
| `site_config { minimum_tls_version = "1.2", ftps_state = "Disabled" }` | |
| `site_config { ip_restriction_default_action = "Deny", scm_ip_restriction_default_action = "Deny" }` | With explicit allow rules |
| `identity` + Key Vault references | No secrets in `app_settings` |

## AKS (`azurerm_kubernetes_cluster`)

| Argument | Secure value |
|:--|:--|
| `local_account_disabled` | `true` |
| `azure_active_directory_role_based_access_control { azure_rbac_enabled = true }` | Entra ID + Azure RBAC for Kubernetes |
| `private_cluster_enabled` | `true`, or `api_server_access_profile` with `authorized_ip_ranges` |
| `oidc_issuer_enabled` + `workload_identity_enabled` | `true` (no pod secrets for Azure access) |
| `azure_policy_enabled` | `true` |
| `run_command_enabled` | `false` in production |
| `default_node_pool { node_public_ip_enabled = false }` | |

## Network

- NSG rules: no `source_address_prefix = "*"` (or `Internet`) to management ports (22, 3389) or
  data ports; use Bastion and JIT.
- Private endpoints with private DNS zones from the connectivity hub; no public IPs on VMs.
- Egress through Azure Firewall or NAT with an allow list for sensitive workloads.

## Identity and RBAC (`azurerm_role_assignment`)

- Never `Owner`, `User Access Administrator` or `Role Based Access Control Administrator` for a
  workload or pipeline identity outside its own resource groups; if a workload must assign roles,
  use an ABAC `condition` restricting which roles and principal types.
- Prefer data-plane roles (`Storage Blob Data Reader`, `Key Vault Secrets User`) over `Contributor`.
- Scope to the resource or resource group, not the subscription.
- Managed identities over app registrations with secrets.

## Logging

- `azurerm_monitor_diagnostic_setting` to the central Log Analytics workspace for every resource
  that supports it (use `allLogs` category group).
- Activity Log exported at subscription level (usually by ALZ policy).

## Scanner mapping

Checkov and Defender for Cloud IaC scanning cover most rows above. Look the rule up by resource
type in the scanner output rather than memorising IDs; record any inline skip with a reason.
