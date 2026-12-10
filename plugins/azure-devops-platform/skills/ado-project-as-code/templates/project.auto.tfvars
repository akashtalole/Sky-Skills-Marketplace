# Inputs for one Azure DevOps project. Copy per project and open a PR.

project = {
  name               = "Payments"
  description        = "Payments platform: API, workers and infrastructure."
  work_item_template = "Agile"
}

repositories = {
  payments-api   = {}
  payments-infra = { pr_build_yaml = "pipelines/pr.yml" }
  # Brownfield move from another Git server (credentials via a service connection, not here):
  # legacy-batch = { import_url = "https://git.example.com/payments/legacy-batch.git" }
}

min_reviewers = 2

environments = {
  dev = {
    subscription_id   = "00000000-0000-0000-0000-000000000001"
    subscription_name = "payments-dev"
  }
  test = {
    subscription_id   = "00000000-0000-0000-0000-000000000002"
    subscription_name = "payments-test"
    approver_group    = "Payments Release Approvers"
  }
  prod = {
    subscription_id   = "00000000-0000-0000-0000-000000000003"
    subscription_name = "payments-prod"
    approver_group    = "Payments Release Approvers"
    production        = true
    key_vault_name    = "kv-payments-prod-weu"
  }
}

teams = {
  "Payments API"      = { description = "API and integrations" }
  "Payments Platform" = { description = "Infrastructure and reliability" }
}

templates_repository = {
  name          = "Platform/pipeline-templates"
  ref           = "refs/heads/main"
  template_path = "pipelines/extends/secure-pipeline.yml"
}

tenant_id                    = "00000000-0000-0000-0000-000000000000"
identity_subscription_id     = "00000000-0000-0000-0000-000000000010"
identity_resource_group_name = "rg-ado-identities-weu"
location                     = "westeurope"
