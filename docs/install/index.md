---
title: Install
layout: default
nav_order: 6
has_children: true
has_toc: false
permalink: /install/
description: "Install Sky Skills in Claude Code, GitHub Copilot CLI, VS Code and the Copilot coding agent."
---

{%- assign repo = site.data.catalog.repository | default: "akashtalole/Sky-Skills-Marketplace" -%}
{%- assign market = site.data.catalog.marketplace.name | default: "sky-skills" -%}

# Install
{: .no_toc }

This repository is a **plugin marketplace** that Claude Code and the GitHub Copilot CLI
both read, and every plugin is a bundle of portable **Agent Skills**. Choose the route
that matches your agent.
{: .fs-6 .fw-300 }

| Agent | Recommended route | Guide |
|:--|:--|:--|
| Claude Code (terminal, IDE, desktop) | Plugin marketplace | [Claude Code]({{ '/install/claude-code/' | relative_url }}) |
| GitHub Copilot CLI | Plugin marketplace | [GitHub Copilot]({{ '/install/github-copilot/' | relative_url }}#copilot-cli) |
| VS Code with GitHub Copilot | Agent plugin marketplace, or a skills folder | [GitHub Copilot]({{ '/install/github-copilot/' | relative_url }}#vs-code) |
| Copilot coding agent (cloud) | Skills committed to the repository | [GitHub Copilot]({{ '/install/github-copilot/' | relative_url }}#copilot-coding-agent) |
| Rolling out to a whole organization | Managed settings | [Enterprise rollout]({{ '/enterprise/' | relative_url }}) |

## The marketplace

| Setting | Value |
|:--|:--|
| **Marketplace name** | `{{ market }}` |
| **Source** | `{{ repo }}` on GitHub |
| **Plugin IDs** | `<plugin>@{{ market }}`, e.g. `engineering-standards@{{ market }}` |
| **Manifest** | [`.claude-plugin/marketplace.json`](https://github.com/{{ repo }}/blob/main/.claude-plugin/marketplace.json) |

{: .note }
Skills change what your agent knows, not what it may do. Plugins that start
[MCP servers]({{ '/mcp/' | relative_url }}) (marked **MCP** in the catalog) give the agent tools that act with
*your* identity, so they start read-only or ask before writing. Hooks are removed from every vendored plugin.
