# Azure DevOps MCP Server

Connects the agent to Azure DevOps through the official [Azure DevOps MCP Server](https://github.com/microsoft/azure-devops-mcp)
(`@azure-devops/mcp`, pinned to **2.11.1**). The agent can read and update work items, backlogs and iterations, browse
repositories and pull requests, inspect pipeline runs and logs, search code, wiki and work items, read test plans,
and list Advanced Security alerts.

## Install

```bash
/plugin install mcp-azure-devops@sky-skills          # Claude Code (after: /plugin marketplace add akashtalole/Sky-Skills-Marketplace)
copilot plugin install mcp-azure-devops@sky-skills   # GitHub Copilot CLI
```

## Requirements

- Node.js 20 or later.
- Azure CLI signed in to the tenant that backs your organization: `az login`.
- The organization **name** (not the URL) in an environment variable before you start the agent:

```bash
export AZURE_DEVOPS_ORG=contoso
```

Optional: set `ado_mcp_project` and `ado_mcp_team` in the same shell to give the server a default project and team.

## What is configured

| Server | Transport | Command |
| --- | --- | --- |
| `azure-devops` | stdio | `npx -y @azure-devops/mcp@2.11.1 $AZURE_DEVOPS_ORG --authentication azcli -d core work work-items repositories pipelines wiki search test-plans advanced-security` |

Remove domains from the `-d` list to expose fewer tools (for example, drop `test-plans` and `wiki` for a Boards-only
setup).

## Remote server (recommended by Microsoft where your client supports it)

Microsoft also hosts the server at `https://mcp.dev.azure.com/{organization}`. It needs no Node.js and supports
`X-MCP-Toolsets` and `X-MCP-Readonly: true` headers, but it signs in with Microsoft Entra OAuth:

- **GitHub Copilot CLI, Visual Studio Code and Visual Studio** sign in without extra setup.
- **Claude Code** needs a custom Entra app registration (redirect URI `http://localhost:3118/callback`, public client
  flows on, delegated permissions on the *Azure DevOps MCP* API). Then replace this plugin's server with
  `"type": "http"`, the URL above and `"oauth": { "clientId": "<app id>", "callbackPort": 3118 }`.

Grant only the read scopes (`wit.read`, `repos.read`, `pipelines.read` and so on) unless the agent must write, and
never grant the legacy `Ado.Mcp.Tools` scope: it overrides the granular ones.
See [Set up the remote Azure DevOps MCP Server](https://learn.microsoft.com/azure/devops/mcp-server/remote-mcp-server).

## Skills

| Skill | Use it for |
| --- | --- |
| `ado-mcp-workflows` | Context pinning, read-then-confirm writes, and recipes for standups, PR review, failed builds and security alerts. |

Pairs with the `azure-devops-platform` plugin (project-as-code, pipeline templates, boards planning, repo governance).
