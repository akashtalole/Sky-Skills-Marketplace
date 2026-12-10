# Partial backend configuration. Supply the values per environment at init time:
#
#   terraform init \
#     -backend-config="resource_group_name=rg-tfstate-prod-weu-001" \
#     -backend-config="storage_account_name=sttfstateprodweu001" \
#     -backend-config="container_name=prod" \
#     -backend-config="key=platform-network/prod.tfstate"
#
# Authentication uses Microsoft Entra ID, never storage keys:
#   - locally: az login (use_cli is the default)
#   - Azure Pipelines / GitHub Actions: ARM_USE_OIDC=true plus the client, tenant and
#     subscription IDs (see the terraform-ado-pipeline and terraform-github-pipeline skills)
# The identity needs "Storage Blob Data Contributor" on the container.

terraform {
  backend "azurerm" {
    use_azuread_auth = true
  }
}
