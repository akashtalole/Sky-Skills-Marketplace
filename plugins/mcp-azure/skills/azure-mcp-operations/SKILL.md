---
name: azure-mcp-operations
description: Use the Azure MCP Server tools to answer questions about a live Azure estate (subscriptions, resource groups, Resource Graph inventory, Monitor logs and metrics, Key Vault, Storage, AKS, Policy, RBAC, pricing). Use when the user asks what exists in Azure, why something is failing, who has access, or what a resource costs, and the Azure MCP server is connected. Read-only first; any change goes through IaC.
license: Apache-2.0
---

# Operate Azure through the Azure MCP Server

The `mcp-azure` plugin starts the Azure MCP Server in read-only mode. Treat it as a fast, authenticated window onto
the estate: good for inventory, diagnosis and evidence. Changes belong in Terraform and the pipeline, not in chat.

## 1. Confirm the connection and the scope

1. Check that the Azure MCP tools are available (tool names start with the server name, for example `azure`). If they
   are not, tell the user to install the `mcp-azure` plugin, run `az login`, and restart the session.
2. List subscriptions first and ask which one (or which management group) the question is about. Never assume the
   default subscription is the right one in an enterprise tenant.
3. Repeat the chosen subscription and resource group back to the user before running anything that returns a lot of
   data.

## 2. Pick the cheapest tool that answers the question

| Question | Reach for |
| --- | --- |
| "What do we have?" / counts / tags / orphaned resources | Resource Graph query (one KQL query beats listing resource by resource) |
| "Why is it failing?" | Resource health, then Monitor logs (Log Analytics KQL) and metrics for the time window |
| "Who can do what?" | Role assignments at the scope, then group membership outside MCP |
| "Is it compliant?" | Policy assignments and compliance state |
| "What will it cost?" | Pricing lookups; for actual spend use Cost Management in the portal or the `azure-cost` plugin |
| Service-specific detail | The namespace tool for that service (storage, keyvault, aks, sql, cosmos, appservice and so on) |

Rules:

- Always bound Log Analytics queries by time (`| where TimeGenerated > ago(1h)`) and `| take` or `summarize` the result.
- Prefer Resource Graph over per-resource calls when the answer spans more than a handful of resources.
- Never ask for, print or store secret values. Key Vault tools may list secret names; do not read values unless the
  user explicitly needs one and understands it will appear in the transcript.

## 3. Report like an engineer

- Lead with the answer, then the evidence: the query you ran and the rows that matter.
- Quote resource IDs exactly so the user can paste them into Terraform `import` blocks or the portal.
- Separate facts (what the tool returned) from inference (what you think it means).

## 4. When a change is needed

The server is read-only on purpose. When the investigation shows a change is needed:

1. Describe the change and its blast radius.
2. Point to where it should be made: the Terraform stack that owns the resource (see the `terraform-platform`
   plugin), or for unmanaged resources, the `terraform-brownfield-import` skill to bring them under code first.
3. If the user insists on a direct change, they must remove `--read-only` themselves on a non-production identity;
   then confirm each write individually before calling the tool.

## Checklist

- [ ] Subscription and resource group confirmed with the user
- [ ] Queries bounded by time and row count
- [ ] No secret values in the transcript
- [ ] Findings cite the query and resource IDs
- [ ] Changes routed to IaC, not made through MCP
