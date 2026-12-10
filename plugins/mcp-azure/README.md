# Azure MCP Server

Connects the agent to Azure through the official [Azure MCP Server](https://github.com/microsoft/mcp/tree/main/servers/Azure.Mcp.Server)
(`@azure/mcp`, pinned to the stable **3.0.3** release) in **read-only** mode. The agent can list subscriptions and
resource groups, query Azure Resource Graph, read Azure Monitor logs and metrics, inspect Key Vault, Storage, AKS,
App Service, SQL, Cosmos DB, Policy and RBAC, and look up pricing, but it cannot change anything.

## Install

```bash
/plugin install mcp-azure@sky-skills          # Claude Code (after: /plugin marketplace add akashtalole/Sky-Skills-Marketplace)
copilot plugin install mcp-azure@sky-skills   # GitHub Copilot CLI
```

## Requirements

- Node.js 20 or later (the server is started with `npx`).
- A signed-in Azure identity: `az login` (or `azd auth login`, or Visual Studio Code's Azure account). The server uses
  the same credential chain as the Azure SDKs, so it sees exactly what your account can see.

## What is configured

| Server | Transport | Command |
| --- | --- | --- |
| `azure` | stdio | `npx -y @azure/mcp@3.0.3 server start --read-only` |

## Change the defaults

- **Allow changes** (create, update, delete): remove `--read-only` from `.mcp.json`. Do this only on a machine and
  identity scoped to non-production subscriptions.
- **Fewer tools**: add `--namespace storage --namespace keyvault` (repeat per service) to expose only those services.
- **Air-gapped or blocked npm**: point npm at your internal registry mirror; the package name and version stay the same.
- **Telemetry**: set `AZURE_MCP_COLLECT_TELEMETRY=false` to switch it off.

Several vendored plugins (`azure`, `azure-advisor`, `azure-kusto-graph-skills`, `azure-local-skills`,
`azure-support`) already start their own Azure MCP server (a prerelease build, read-write), which their skills rely on.
Install `mcp-azure` when you want Azure access **without** those plugins, for example on an auditor's or reviewer's
machine that must stay read-only. If you install both, the agent sees every Azure tool twice.

## Skills

| Skill | Use it for |
| --- | --- |
| `azure-mcp-operations` | Answering questions about live Azure estates with the Azure MCP tools, scoped and read-only first. |
