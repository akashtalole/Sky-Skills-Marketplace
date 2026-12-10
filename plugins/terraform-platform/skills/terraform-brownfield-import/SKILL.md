---
name: terraform-brownfield-import
description: Bring existing (brownfield) Azure resources under Terraform management without recreating them - inventory with Azure Resource Graph, generate configuration with aztfexport or Terraform import blocks, refactor to the platform standards and Azure Verified Modules, prove a zero-diff plan, then hand the stack to the pipeline and lock down manual changes. Use when adopting portal-, script- or ARM/Bicep-built estates, consolidating ClickOps, or splitting a large import into stacks.
license: Apache-2.0
metadata:
  owner: Platform Engineering
  version: "1.0"
---

# Brownfield import: existing Azure resources into Terraform

The goal is a stack where `terraform plan` shows **no changes** against what already runs, the
code meets `terraform-azure-standards`, and from then on changes only go through the pipeline.
Imports never modify Azure, but the first `apply` after an import can, so the gate in step 5 is
mandatory.

```text
1 inventory ─► 2 scope stacks ─► 3 generate config ─► 4 refactor ─► 5 zero-diff gate ─► 6 apply via pipeline ─► 7 lock down
   (ARG)        (blast radius)    (aztfexport /         (AVM,         (plan JSON:         (import is recorded   (RBAC, policy,
                                   import blocks)        naming)       no-op only)         in state)             drift job)
```

| File | Purpose |
|:--|:--|
| [templates/inventory.kql](templates/inventory.kql) | Resource Graph query: what exists in the scope, by type, with tags and owner |
| [templates/imports.tf](templates/imports.tf) | `import` blocks, single and `for_each`, for azurerm and azapi |
| [templates/zero-diff-gate.sh](templates/zero-diff-gate.sh) | Fails unless every planned change is a no-op import |

## 1. Inventory

Run [templates/inventory.kql](templates/inventory.kql) with `az graph query -q "$(cat inventory.kql)" --first 1000`
(or the Azure MCP server, read-only) against the subscriptions in scope. Record:

- Resource types and counts; types without an azurerm resource need `azapi_resource`.
- Child resources created as side effects (OS disks, NIC IP configs, default rules): these are
  usually **not** imported separately.
- Resources with locks (`az lock list`), deny assignments or active deployments from another tool (Bicep, ARM,
  another Terraform state). A resource must have **exactly one** owner: never import a resource
  that another state or pipeline still deploys.
- Secrets in configuration (connection strings, keys): these must move to Key Vault references
  or `ephemeral` resources rather than land in `.tf` files.

## 2. Scope stacks before generating code

Split by lifecycle and blast radius, the same way a greenfield estate would be split:
networking/connectivity, shared platform services, then one stack per workload and environment.
Keep each stack to a few hundred resources so plans stay readable. Write the split down as a
table (stack → resource groups/IDs → owner team) and agree it before importing anything.

## 3. Generate configuration

Pick one route per stack. Both produce `import` blocks, so the import happens in a reviewed plan,
not as an out-of-band `terraform import`.

**Route A: Azure Export for Terraform (`aztfexport`)**, best for discovery of whole resource groups.

```bash
mkdir -p export/<stack> && cd export/<stack>
# Non-interactive, configuration only, plus import blocks and a mapping file you can edit
aztfexport resource-group --non-interactive --hcl-only --generate-import-block \
  --generate-mapping-file <resource-group-name>
# Other scopes: `aztfexport resource <id>`, `aztfexport query "<ARG where predicate>"`,
# and `aztfexport mapping-file <file>` to re-run from an edited mapping (rename, drop resources).
# `--provider-name=azapi` exports azapi resources instead of azurerm.
```

Treat the output as raw material: it is flat, uses generated names and contains every property.
Check `aztfexportSkippedResources.txt` for resources it could not map. Run `aztfexport --help`
for the flags of the installed version before scripting it.

**Route B: hand-written `import` blocks with generated config**, best for a known, small set.

1. Write one `import` block per resource with the target address (see [templates/imports.tf](templates/imports.tf)).
2. Run `terraform plan -generate-config-out=generated.tf`. Terraform writes resource blocks for
   import targets that have no configuration yet.
3. Move the generated blocks into the right files, then convert repeated resources to a map and a
   `for_each` import (Terraform 1.7+). Generate one resource at a time when unsure.

For large estates where the provider supports list resources, Terraform Search
(`terraform query`, Terraform 1.14+) can discover and generate config in bulk: see the vendored
`terraform:terraform-search-import` skill.

## 4. Refactor to the standards

Do this **before** the first apply, while every address is still only planned:

- Replace raw resources with **Azure Verified Modules** where one exists (`terraform:azure-verified-modules`).
  Import into the module address, e.g. `module.vnet.azurerm_virtual_network.this`; check the
  module source for the exact address. If a module would force a replacement (a property the
  module sets differently and cannot be changed in place), keep the raw resource for now and
  record it as debt.
- Rename resources to meaningful addresses; drop properties that equal provider defaults; turn
  literals into variables per environment; apply the tag policy.
- Remove read-only and computed attributes the generator copied in.
- Never put secret values in code: use `ignore_changes` only for values that a separate process
  legitimately owns (for example, autoscale-managed capacity), and comment why.
- After the first apply, later address changes use `moved` blocks. To hand a resource back to
  another owner without destroying it, use a `removed` block with `lifecycle { destroy = false }`.

## 5. Zero-diff gate

Run `terraform plan -out=tfplan` and then [templates/zero-diff-gate.sh](templates/zero-diff-gate.sh) `tfplan`.
It reads `terraform show -json` and **fails** if any resource change is anything but a no-op
(an import with no update). Iterate on the code until it passes.

- If a difference is intentional (for example, adding the mandatory tags), make that a
  **separate, later** change through the normal pipeline, never part of the import.
- `replace` or `delete` actions in an import plan are a stop: something is mis-mapped.

## 6. Apply through the pipeline

Commit the code with the `import` blocks to a branch; the PR runs the plan (`terraform-ado-pipeline`
or `terraform-github-pipeline`) with the gate script as an extra step. After approval, apply
records the imports in remote state. Then delete the `import` blocks in a follow-up PR: they are
no-ops once imported, but removing them keeps the code clean.

## 7. Lock down

The estate is only "adopted" when nothing else changes it:

- Remove standing `Contributor`/`Owner` for humans on the scope; give them `Reader` and use
  just-in-time elevation (PIM) for break-glass.
- Pipelines' apply identities are the only writers (see the role table in `terraform-ado-pipeline`).
- Turn on the nightly drift detection job; drift is a bug assigned to the stack owner.
- Add `CanNotDelete` locks to stateful resources (databases, Key Vaults, storage with data).
- Retire the old deployment path (ARM/Bicep pipeline, runbook, script) in the same change window.

## Review checklist

- [ ] Every imported resource has exactly one owner, and no other pipeline deploys it
- [ ] Stacks scoped by lifecycle; each plan stays reviewable
- [ ] Generated code refactored: AVM where possible, standard names, variables, tags policy
- [ ] No secrets, keys or connection strings in `.tf` or `.tfvars`
- [ ] Zero-diff gate passes; intentional changes deferred to a separate PR
- [ ] Imports applied by the pipeline, not from a laptop
- [ ] Human write access removed, drift detection on, old deployment path retired
