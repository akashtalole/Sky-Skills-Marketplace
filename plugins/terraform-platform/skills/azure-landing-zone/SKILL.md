---
name: azure-landing-zone
description: Design, deploy and extend Azure landing zones with Terraform and Azure Verified Modules - the management group and policy hierarchy (avm-ptn-alz with the alz provider library), management and connectivity (hub-and-spoke or Virtual WAN), and subscription vending for application landing zones with networking, identities and OIDC federated credentials. Use for greenfield platform builds, adding landing zones on request, or reviewing an existing ALZ estate against the reference architecture.
license: Apache-2.0
metadata:
  owner: Platform Engineering
  version: "1.0"
---

# Azure landing zones with Terraform

Two layers, owned by different teams, deployed by different stacks:

| Layer | What | Module(s) | Owner |
|:--|:--|:--|:--|
| Platform landing zone | Management groups, policy, RBAC; Log Analytics and monitoring; hub network or Virtual WAN, firewall, DNS | `Azure/avm-ptn-alz/azurerm`, `Azure/avm-ptn-alz-management/azurerm`, `Azure/avm-ptn-hubnetworking/azurerm` or `Azure/avm-ptn-virtualwan/azurerm` | Platform team |
| Application landing zones | One subscription per workload and environment: placed in the right management group, spoke network peered to the hub, resource groups, deployment identities, budgets | `Azure/avm-ptn-alz-sub-vending/azure` (successor of the archived `Azure/lz-vending/azurerm`) | Platform team vends; workload team deploys inside |

| File | Purpose |
|:--|:--|
| [templates/platform/main.tf](templates/platform/main.tf) | Management group hierarchy and policy from the ALZ library, plus management resources |
| [templates/vending/main.tf](templates/vending/main.tf) | One module call per landing zone, driven by YAML files |
| [templates/vending/landing-zones/app1-prod.yaml](templates/vending/landing-zones/app1-prod.yaml) | A landing zone request: the only file an application team edits |

## Greenfield: start from the accelerator

Do not hand-assemble a platform landing zone. The **Azure Landing Zones IaC Accelerator**
(<https://aka.ms/alz/accelerator>) bootstraps everything around the code: state storage, managed
identities with federated credentials, the repository, and plan/apply pipelines for **Azure DevOps
or GitHub**. Its Terraform starter (`platform_landing_zone` in `Azure/alz-terraform-accelerator`)
wires the modules above together and is driven by a `.tfvars` file.

1. **Plan:** choose Terraform, the VCS (Azure DevOps or GitHub), and a scenario: hub-and-spoke
   or Virtual WAN, with or without Azure Firewall, single or multi-region.
2. **Prerequisites:** a bootstrap subscription plus management, connectivity and identity
   subscriptions; an identity with Owner at the intermediate root management group for the
   bootstrap only.
3. **Bootstrap:** run the accelerator's PowerShell module as its guide describes. Review the
   generated pipelines against `terraform-ado-pipeline` or `terraform-github-pipeline` (approvals,
   branch control, plan artifact, destroy guard).
4. **Run:** customise the `.tfvars` (management group names, regions, address spaces, policy
   overrides), open a PR, review the plan, approve, apply.
5. Then vend application landing zones (below).

For a smaller build, or to understand what the starter does, [templates/platform/main.tf](templates/platform/main.tf)
shows the core: the `alz` provider loads the **ALZ library** (archetypes, policy definitions,
assignments), and `avm-ptn-alz` deploys the `alz` architecture under the tenant root group.

### Decisions to record as ADRs

- Management group names and the intermediate root (never deploy under the tenant root directly).
- Regions and the address plan: one non-overlapping supernet per region; spokes get slices of it.
- Hub-and-spoke vs Virtual WAN; Azure Firewall SKU; DNS (private DNS zones centralised in
  connectivity, linked by policy).
- Which ALZ policy assignments start in `DoNotEnforce` (audit first, then enforce), and their
  non-compliance messages.
- Library version: pin `ref` of `platform/alz` to a release of the ALZ library and upgrade it on
  purpose, through a PR, reading the release notes for new or changed assignments.

### Provider versions

At the time of writing, `avm-ptn-alz-management` requires azurerm `~> 4.35` and
`avm-ptn-hubnetworking` and `avm-ptn-virtualwan` require azurerm below 5.0, while workload stacks
use azurerm 5.x (see `terraform-azure-standards`). Pin the **platform** stacks to what their
modules allow and let `terraform init` tell you when that changes. Never mix two platform layers
in one state just to share a provider version.

## Subscription vending

Every application landing zone is a YAML file in the vending repository, reviewed by the
platform team, applied by the vending pipeline:

1. The application team copies [templates/vending/landing-zones/app1-prod.yaml](templates/vending/landing-zones/app1-prod.yaml)
   and opens a PR (or an Azure Boards / GitHub issue form creates the PR for them).
2. CI checks the request: name format, unique and non-overlapping address space inside the
   region's supernet, a management group from the allowed list (`corp` or `online`), owners exist,
   budget set.
3. The plan shows exactly one new subscription with its spoke, peering, resource groups and
   identities. The platform team approves; the pipeline applies.
4. Output for the application team: subscription ID, the deploy identity's client ID, and the
   backend settings. With GitHub, federated credentials are bound to the team's repository
   environments; with Azure DevOps, to their service connections.

Rules the vending code enforces:

- **Subscriptions are never deleted by Terraform.** Cancelling is a manual, approved process.
- Spokes peer to the hub (or connect to the vWAN hub); `use_remote_gateways` only when the hub
  has a gateway. No spoke-to-spoke peering unless the request says why.
- One user-assigned managed identity per environment for plan and one for apply, with federated
  credentials only: no secrets. The plan identity gets Reader; the apply identity gets Contributor
  (plus scoped User Access Administrator only if the workload must assign roles, with an ABAC
  condition that limits which roles).
- Tags: owner, cost centre, data classification, environment, on the subscription itself.
- Every landing zone gets a budget with alerts to the owners.

## Brownfield: aligning an existing estate

1. **Assess** against the reference architecture: management group tree, policy assignments
   and compliance, subscriptions in the wrong place, hub/spoke topology, RBAC at broad scopes.
   The vendored `azure:azure-compliance` and `azure:azure-enterprise-infra-planner` skills help.
2. **Adopt the hierarchy first.** Deploy the ALZ management groups alongside the existing ones,
   with policy assignments in `DoNotEnforce`. Move subscriptions in waves with
   `subscription_placement`, watching compliance before enforcing.
3. **Import existing platform resources** (hub VNet, firewall, Log Analytics) with
   `terraform-brownfield-import` and its zero-diff gate. Only then switch them to AVM addresses.
4. **Vend new workloads** the new way immediately, so the old pattern stops growing.

## Review checklist

- [ ] Platform landing zone bootstrapped with the accelerator (or a documented reason not to)
- [ ] Intermediate root management group; nothing deployed at tenant root
- [ ] ALZ library `ref` pinned; policy enforcement staged from audit to enforce
- [ ] Address plan documented; vending CI rejects overlaps
- [ ] Platform and vending stacks separate, each with its own state and pipeline
- [ ] Vended identities use federated credentials only; plan and apply identities separate
- [ ] Subscriptions are never destroyed by Terraform; budgets and tags on every landing zone
