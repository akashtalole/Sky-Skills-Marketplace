# GitHub MCP Server

Connects the agent to GitHub's hosted [GitHub MCP Server](https://github.com/github/github-mcp-server) at
`https://api.githubcopilot.com/mcp/`. The configured toolsets let the agent read and work with repositories, issues,
pull requests and GitHub Actions, and read code scanning, Dependabot and secret scanning alerts.

## Install

```bash
/plugin install mcp-github@sky-skills          # Claude Code (after: /plugin marketplace add akashtalole/Sky-Skills-Marketplace)
copilot plugin install mcp-github@sky-skills   # GitHub Copilot CLI
```

## Requirements

- A GitHub token in an environment variable before you start the agent. Prefer a **fine-grained personal access
  token** limited to the repositories the agent needs, with read-only permissions unless it must write:

```bash
export GITHUB_PERSONAL_ACCESS_TOKEN=<token>
```

- If your enterprise enforces SSO or IP allow lists, authorize the token for the organization and allow
  `api.githubcopilot.com` through the proxy.

GitHub Copilot CLI and Visual Studio Code already include the GitHub MCP server; this plugin is mainly for Claude
Code and other MCP clients.

## What is configured

| Server | Transport | URL | Toolsets |
| --- | --- | --- | --- |
| `github` | HTTP | `https://api.githubcopilot.com/mcp/` | `repos, issues, pull_requests, actions, code_security, dependabot, secret_protection` |

## Change the defaults

- **Read-only**: add the header `"X-MCP-Readonly": "true"` (or use the URL `https://api.githubcopilot.com/mcp/readonly`).
  Recommended for shared machines and for audit or review-only use.
- **Other toolsets**: edit `X-MCP-Toolsets` (for example add `projects`, `discussions`, `orgs`). Unknown names are
  ignored.
- **Lockdown**: add `"X-MCP-Lockdown": "true"` to hide public issue content from users without push access, a useful
  guard against prompt injection from public issues.

## Skills

| Skill | Use it for |
| --- | --- |
| `github-mcp-workflows` | Scoped, confirm-before-write recipes for PR review, failed workflow triage, issue triage and security alerts. |
