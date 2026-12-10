---
name: terraform-mcp-research
description: Ground Terraform work in live Terraform Registry data through the Terraform MCP Server - resolve current provider and module versions, read exact resource arguments (azurerm, azapi, azuredevops), inspect Azure Verified Module inputs and outputs, and find policies, before writing, upgrading or reviewing Terraform. Use whenever the agent is about to write HCL, bump a provider, adopt an AVM module or explain an argument, and the terraform MCP server is connected.
license: Apache-2.0
---

# Research Terraform against the live registry

Provider schemas change every few weeks and major versions rename arguments (azurerm 4.x to 5.x is a good example).
The `mcp-terraform` plugin lets the agent check the registry instead of guessing. Use it before writing HCL, not after
`terraform validate` fails.

## 1. Before writing any resource

1. Resolve the **latest provider version** for each provider you will use (for Azure: `hashicorp/azurerm`,
   `Azure/azapi`, `microsoft/azuredevops`) and compare it with the constraint in the stack's `versions.tf`.
2. Fetch the **resource documentation** for every resource type you are about to write, for the major version the
   stack is pinned to. Copy argument names from the docs, not from memory.
3. Note arguments that are deprecated or renamed in that version, and secure-default arguments (public network
   access, TLS minimum, local auth, shared keys) so the `iac-security-review` skill passes first time.

## 2. Before adopting a module

1. Search the registry for an **Azure Verified Module** first (`Azure/avm-res-*` for a resource, `Azure/avm-ptn-*` for
   a pattern) before writing raw resources or using a community module.
2. Read the module's **latest version**, its required inputs, its outputs and its provider constraints. Pattern
   modules often pin an older azurerm major; put them in a stack whose provider constraint satisfies them.
3. Pin the exact module version in the code. Never use an unpinned `source`.

## 3. When upgrading

1. Get the latest provider version and read the upgrade guide or changelog entries between the current and target
   version.
2. List every resource type in the stack and check each against the target version's docs for removed or renamed
   arguments.
3. Produce the upgrade as one change per stack, with `terraform plan` expected to show no replacements; anything
   that would replace a resource needs a `moved` block or an explicit sign-off.

## 4. When reviewing a pull request

For each changed resource, check the arguments against the docs for the pinned version and flag: misspelled or
removed arguments, missing secure defaults, unpinned modules, and version constraints looser than `~>` on the minor.

## Rules

- Cite what you looked up (provider, version, resource) in the answer so a reviewer can check it.
- If the server is not connected, say so and mark generated HCL as unverified rather than presenting it as current.
- Workspace and run tools (HCP Terraform, Terraform Enterprise) are off by default; use them read-only, and never
  trigger an apply from the agent. Applies go through the pipeline.

## Checklist

- [ ] Provider versions resolved and compared with `versions.tf`
- [ ] Every resource's arguments checked against the pinned major version
- [ ] AVM checked before raw resources; module versions pinned
- [ ] Lookups cited in the response
