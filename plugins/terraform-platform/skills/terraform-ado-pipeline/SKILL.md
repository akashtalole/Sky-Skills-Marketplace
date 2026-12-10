---
name: terraform-ado-pipeline
description: Build or review an Azure Pipelines YAML pipeline that runs Terraform on Azure with workload identity federation - validate, lint and scan, plan per environment, publish the saved plan, approve through an Azure DevOps environment, apply exactly that plan, guard against destroys, and detect drift on a schedule. Use for new Terraform pipelines, migrating classic or secret-based pipelines, or hardening an existing one.
license: Apache-2.0
metadata:
  owner: Platform Engineering
  version: "1.0"
---

# Terraform pipelines in Azure DevOps

Produce pipelines that follow this flow. Start from the templates and adapt names, paths and
environments; do not invent a different structure.

```text
PR ──► validate ──► plan(dev) ──► plan(test) ──► plan(prod)        (no apply on PRs)
main ─► validate ──► plan(dev) ─► [approve] ─► apply(dev) ─► plan(test) ─► [approve] ─► apply(test) ─► …
nightly ─► plan(each env, -detailed-exitcode) ─► drift? ─► work item + warning
```

| File | Purpose |
|:--|:--|
| [templates/azure-pipelines.yml](templates/azure-pipelines.yml) | The stack's pipeline: stages per environment |
| [templates/terraform-steps.yml](templates/terraform-steps.yml) | Step template for validate, plan and apply (keep it in the central templates repository) |
| [templates/drift-detection.yml](templates/drift-detection.yml) | Scheduled drift detection |

## Non-negotiables

1. **No secrets.** Each environment uses an Azure Resource Manager service connection with
   **workload identity federation**. Never a client secret, never storage account keys.
2. **Apply the plan that was reviewed.** The plan stage writes `tfplan` and publishes it as a
   pipeline artifact; the apply stage downloads it and runs `terraform apply tfplan`. Never run
   `terraform apply -auto-approve` without a plan file. If state moved since the plan, Terraform
   rejects the stale plan and the run must be re-planned.
3. **Approval at the environment, not in YAML.** Apply jobs are `deployment` jobs that target an
   Azure DevOps environment (`tf-<stack>-<env>`). The environment carries the checks:
   - Approvals (production: two approvers, requester cannot approve)
   - Branch control: only `refs/heads/main`
   - Exclusive lock, and `lockBehavior: sequential` on the apply stage, so applies never overlap
   - Required template: the pipeline must extend the central template (see `ado-pipeline-templates`)
   Put the same branch control and required template checks on the production service connection.
4. **Destroy guard.** The plan step counts `delete` actions with `terraform show -json`. Any destroy
   fails the run unless the run was queued with `allowDestroy: true`, which itself needs the
   environment approval.
5. **Pinned tools.** Terraform is installed at the version in `terraformVersion` and its checksum
   verified. Providers come from the committed `.terraform.lock.hcl`.
6. **PRs only plan.** Apply stages run only for `refs/heads/main` and only when the plan has changes.

## Authentication with workload identity federation

The step template runs Terraform inside `AzureCLI@2` with `addSpnToEnvironment: true`, then hands the
identity to the azurerm provider and backend through OIDC so tokens refresh during long applies:

```bash
export ARM_USE_OIDC=true
export ARM_CLIENT_ID="$servicePrincipalId"        # set by addSpnToEnvironment
export ARM_TENANT_ID="$tenantId"
export ARM_SUBSCRIPTION_ID="<subscription id>"
export ARM_ADO_PIPELINE_SERVICE_CONNECTION_ID="<service connection GUID>"   # provider
export ARM_OIDC_AZURE_SERVICE_CONNECTION_ID="<service connection GUID>"     # backend
# plus env: SYSTEM_ACCESSTOKEN: $(System.AccessToken), SYSTEM_OIDCREQUESTURI: $(System.OidcRequestUri)
```

The service connection GUID is on the service connection's page (`resourceId` in its URL) or from
`az devops service-endpoint list`. Provision the identity, service connection and federated
credential with Terraform using the `ado-project-as-code` skill.

Per environment the identity needs:

| Scope | Role |
|:--|:--|
| Target subscription or resource groups | `Contributor`, or a custom role; add `Role Based Access Control Administrator` with a condition only if the stack assigns roles |
| State container | `Storage Blob Data Contributor` |
| Key Vaults read by data sources | `Key Vault Secrets User` |

For stricter separation, give each environment a **plan** connection (Reader plus state access, used
by PR runs) and an **apply** connection (protected by the checks above).

## Plan output for reviewers

The plan job publishes `plan.txt` and a summary with counts of add, change and destroy. Ask the agent
to summarise a plan before approving: list replacements and destroys first, then changes to network
exposure, identity and RBAC, then everything else.

## Adapting the templates

- **Multiple stacks:** one pipeline per stack, each with its own `paths` trigger, all extending the
  same template. Order dependent stacks with pipeline resource triggers, not one giant pipeline.
- **Self-hosted agents** (private endpoints to state or targets): set `pool.name` to a managed DevOps
  pool or scale-set agent pool inside the virtual network; nothing else changes.
- **HCP Terraform / Terraform Enterprise:** keep validate and scanning here, but let HCP Terraform run
  plan and apply through its VCS workflow or API; the approval then lives in HCP Terraform.
- **Existing pipelines with secrets:** convert the service connection to workload identity
  federation in place (Azure DevOps offers a *Convert* action), then replace `ARM_CLIENT_SECRET`
  usage with the exports above.

## Drift detection

[templates/drift-detection.yml](templates/drift-detection.yml) runs nightly, plans every environment
with `-detailed-exitcode` and, when exit code 2 shows drift, opens a Bug in the stack's area path and
marks the run *succeeded with issues*. Treat drift as an incident: either codify the manual change or
re-apply to remove it, never ignore it.

## Review checklist for an existing pipeline

- [ ] Any `ARM_CLIENT_SECRET`, `ARM_ACCESS_KEY`, SAS token or PAT in variables or variable groups
- [ ] `apply -auto-approve` without a saved plan, or plan and apply in the same job
- [ ] Apply jobs that are plain `job:` instead of `deployment:` (no environment checks)
- [ ] Missing branch control or exclusive lock on production
- [ ] Terraform or providers not pinned; lock file not committed
- [ ] Scanners missing or set to never fail
- [ ] Plan artifacts retained longer than needed (they can contain sensitive values)
