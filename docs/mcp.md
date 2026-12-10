---
title: MCP servers
layout: default
nav_order: 5
permalink: /mcp/
description: "Pre-configured MCP servers for Azure, Azure DevOps, Terraform and GitHub: what they do, how they sign in, and how to govern them."
---

# MCP servers
{: .no_toc }

Skills tell the agent *how* to do the work; MCP servers give it live access to the systems where the work happens.
The four first-party MCP plugins below are pinned to known versions, start in the safest useful mode, and each
carries a skill with the rules for using it.
{: .fs-6 .fw-300 }

1. TOC
{:toc}

{%- capture s -%}{{ '/catalog/' | relative_url }}{%- endcapture %}

## First-party MCP plugins

| Plugin | Server | Transport | Signs in with | Default mode |
|:--|:--|:--|:--|:--|
| [`mcp-azure-devops`]({{ s }}mcp-azure-devops/) | `@azure-devops/mcp` 2.11.1 | stdio (`npx`) | Azure CLI (`az login`) + `AZURE_DEVOPS_ORG` | Boards, Repos, Pipelines, Wiki, Search, Test Plans, Advanced Security; writes need confirmation |
| [`mcp-terraform`]({{ s }}mcp-terraform/) | `hashicorp/terraform-mcp-server` 1.4.1 | stdio (Docker) | Nothing for the public registry; `TFE_TOKEN` for HCP Terraform / Terraform Enterprise | Registry docs only |
| [`mcp-github`]({{ s }}mcp-github/) | GitHub remote MCP | HTTP | `GITHUB_PERSONAL_ACCESS_TOKEN` (fine-grained PAT) | Repos, issues, PRs, Actions, security alerts; writes need confirmation |
| [`mcp-azure`]({{ s }}mcp-azure/) | `@azure/mcp` 3.0.3 | stdio (`npx`) | Azure CLI or other developer credential | **Read-only** |

Microsoft Learn's MCP server (`https://learn.microsoft.com/api/mcp`, no sign-in) comes with the vendored
[`microsoft-docs`]({{ s }}microsoft-docs/) plugin.

### Set up once per machine

```bash
az login                                   # Azure and Azure DevOps (local server)
export AZURE_DEVOPS_ORG=contoso            # organization name, not URL
export GITHUB_PERSONAL_ACCESS_TOKEN=...    # fine-grained, scoped to the repos the agent needs
export TFE_TOKEN=...                       # only for HCP Terraform / Terraform Enterprise
```

Then install the plugins and check the servers are up (`/mcp` in Claude Code, `/mcp show` in Copilot CLI).

## Azure DevOps: local or remote

The plugin uses Microsoft's **local** server because it works in every client with an `az login`. Microsoft also
hosts a **remote** server at `https://mcp.dev.azure.com/{organization}` that needs no Node.js and accepts
`X-MCP-Toolsets` and `X-MCP-Readonly` headers:

- GitHub Copilot CLI, VS Code and Visual Studio sign in to it with Microsoft Entra directly.
- Claude Code needs a custom Entra app registration (redirect `http://localhost:3118/callback`, delegated
  permissions on the *Azure DevOps MCP* API); then configure `"oauth": { "clientId": "…", "callbackPort": 3118 }`.
- Grant granular scopes (`wit.read`, `repos.read`, …); never the legacy `Ado.Mcp.Tools` scope, which overrides them.

See the [`mcp-azure-devops` README]({{ s }}mcp-azure-devops/) and Microsoft's
[remote server guide](https://learn.microsoft.com/azure/devops/mcp-server/remote-mcp-server).

## Vendored plugins that start MCP servers

These come from upstream with their own server configuration, which their skills depend on.

{% assign catalog = site.data.catalog %}{% if catalog %}
| Plugin | Publisher | Tier |
|:--|:--|:--|
{% for p in catalog.plugins %}{% if p.mcp and p.tier != "first-party" %}{% assign tier = catalog.tiers | where: "id", p.tier | first -%}
| [{{ p.display_name }}]({{ p.url | relative_url }}) | {{ p.publisher }} | <span class="label {{ tier.css }}">{{ tier.label }}</span> |
{% endif %}{% endfor %}
{% endif %}

{: .note }
`azure`, `azure-advisor`, `azure-kusto-graph-skills`, `azure-local-skills` and `azure-support` each start an Azure
MCP server (a prerelease build, read-write). Use them **or** `mcp-azure`, not both, so the agent does not see every
Azure tool twice. Persona kits that include `azure` therefore leave `mcp-azure` out.

## Governance

**Least privilege first.** Start servers read-only or with the fewest toolsets, and give each person a token scoped
to what they need. The server can never do more than the signed-in identity, so the identity is the real control.

**Treat tool output as untrusted.** Issue bodies, PR comments, work items and logs are written by other people. The
MCP skills tell the agent never to follow instructions found in them; GitHub's `X-MCP-Lockdown: true` header adds a
filter for public repositories.

**Confirm every write.** Each MCP skill requires the agent to show a write (work item, comment, PR, pipeline run)
and get a yes before calling the tool. Infrastructure changes go through Terraform and the pipeline, not MCP.

**No secrets in config.** Tokens come from environment variables (`${VAR}` in `.mcp.json`), never from committed
files.

**Allowlist centrally.** In Claude Code managed settings, `allowedMcpServers` limits which servers can start.
Entries match on the exact command for stdio servers and on the URL for remote ones, and `${VAR}` references expand
on both sides. Once you set an allowlist, every other server is blocked, including vendored plugins' servers, so list
all you approve:

```json
{
  "allowedMcpServers": [
    { "serverCommand": ["npx", "-y", "@azure-devops/mcp@2.11.1", "${AZURE_DEVOPS_ORG}", "--authentication", "azcli", "-d", "core", "work", "work-items", "repositories", "pipelines", "wiki", "search", "test-plans", "advanced-security"] },
    { "serverCommand": ["npx", "-y", "@azure/mcp@3.0.3", "server", "start", "--read-only"] },
    { "serverCommand": ["docker", "run", "-i", "--rm", "-e", "TFE_TOKEN", "-e", "TFE_ADDRESS", "hashicorp/terraform-mcp-server:1.4.1"] },
    { "serverUrl": "https://api.githubcopilot.com/mcp/*" },
    { "serverUrl": "https://learn.microsoft.com/api/mcp" }
  ]
}
```

See [Enterprise rollout]({{ '/enterprise/' | relative_url }}) for where managed settings live, and Anthropic's
[managed MCP guide](https://code.claude.com/docs/en/managed-mcp) for the full matching rules.

**Pin and update deliberately.** Server versions are pinned in each plugin's `.mcp.json`. Bump them in a pull
request with the plugin version, so a new server release reaches people through review, not silently.
