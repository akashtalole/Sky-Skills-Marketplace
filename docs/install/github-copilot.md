---
title: GitHub Copilot
parent: Install
nav_order: 2
permalink: /install/github-copilot/
description: "Use Sky Skills with the GitHub Copilot CLI, VS Code and the Copilot coding agent."
---

{%- assign repo = site.data.catalog.repository | default: "akashtalole/Sky-Skills-Marketplace" -%}
{%- assign market = site.data.catalog.marketplace.name | default: "sky-skills" -%}
{%- assign repo_dir = repo | split: '/' | last -%}

# GitHub Copilot
{: .no_toc }

GitHub Copilot supports the same Agent Skills format as Claude Code, and the
Copilot CLI reads this repository's marketplace manifest directly.
{: .fs-6 .fw-300 }

<details open markdown="block">
  <summary>On this page</summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

## Copilot CLI

<ol class="steps" markdown="1">
<li markdown="1">
**Add the marketplace.**

```bash
copilot plugin marketplace add {{ repo }}
```

In an interactive session, use `/plugin marketplace add {{ repo }}` instead.
</li>
<li markdown="1">
**Browse and install.**

```bash
copilot plugin marketplace browse {{ market }}
copilot plugin install engineering-standards@{{ market }}
```
</li>
<li markdown="1">
**Manage.** Use `copilot plugin list`, `copilot plugin update <plugin>`,
`copilot plugin disable <plugin>` and `copilot plugin uninstall <plugin>`.
</li>
</ol>

{: .note }
The Copilot CLI names a marketplace after the `name` field in its manifest, so this
one is always `{{ market }}`, whatever the repository is called.

## VS Code

VS Code's Copilot agent mode can install plugins from a marketplace. Add
`{{ repo }}` as a marketplace in the **Agent Customizations** editor, or under the
`chat.plugins.marketplaces` setting:

```json
{
  "chat.plugins.marketplaces": ["{{ repo }}"]
}
```

{: .warning }
VS Code labels its plugin marketplace settings as experimental, and your
organization's policy may restrict them. If they're unavailable to you, use a
skills folder instead (below). That works in every VS Code version that supports
Agent Skills.

**Skills folder.** VS Code reads personal skills from `~/.copilot/skills/` and
project skills from `.github/skills/`. Copy skills there with the install script:

```bash
git clone https://github.com/{{ repo }}.git
cd {{ repo_dir }}
./scripts/install-skills.sh --target copilot --plugin engineering-standards
```

## Copilot coding agent

The cloud coding agent reads skills that are committed to the repository it works
on, in `.github/skills/`. Copy the skills you want into the target repository and
commit them:

```bash
./scripts/install-skills.sh --target repo --dest ../my-service --plugin devops-toolkit
cd ../my-service
git add .github/skills
git commit -m "chore: add devops-toolkit skills from {{ market }}"
```

Re-run the script with `--force` to pick up new versions of those skills.

## Personal skills in the Copilot CLI

If you'd rather not install plugins, copy skills to your personal folder:

```bash
./scripts/install-skills.sh --target copilot --persona devops  # one persona kit
./scripts/install-skills.sh --target copilot --scenario azure-landing-zone  # one scenario's skills
./scripts/install-skills.sh --target copilot --approach low-code            # every low-code scenario's skills
./scripts/install-skills.sh --target copilot --stage test --track low-code  # one lifecycle stage of one app track
./scripts/install-skills.sh --target copilot --tier first-party  # only our own skills
./scripts/install-skills.sh --target copilot --skill code-review --skill adr
```

Then run `/skills reload` in an open session, or start a new one.

## install-skills.sh reference

| Option | Effect |
|:--|:--|
| `--target copilot` | Install into `~/.copilot/skills` |
| `--target claude` | Install into `~/.claude/skills` |
| `--target agents` | Install into `~/.agents/skills` |
| `--target repo --dest DIR` | Install into `DIR/.github/skills` |
| `--dest DIR` | Install into any folder |
| `--plugin NAME` | Only that plugin's skills (repeatable) |
| `--persona ID` | Only the plugins in that persona kit: `devops`, `security`, `developer`, `lowcode`, `architect`, `data` (repeatable) |
| `--scenario ID` | Only the skills an [end-to-end scenario]({{ '/scenarios/' | relative_url }}) uses, e.g. `azure-landing-zone` (repeatable) |
| `--approach ID` | The skills of every scenario built that way: `low-code`, `pro-code` or `fusion` (repeatable). A skill name two plugins share is installed once, so use `--scenario` for one scenario's complete kit |
| `--tier TIER` | Only plugins of that trust tier: `first-party`, `vendor-official`, `community` (repeatable) |
| `--stage ID` | Only the skills the [app lifecycle]({{ '/sdlc/' | relative_url }}) maps to that stage: `plan`, `design`, `build`, `test`, `secure`, `release`, `operate`, `optimise` or `all` (repeatable) |
| `--track ID` | Only the skills the app lifecycle maps to that track: `pro-code`, `low-code`, `agents`, `data`, `platform` or `all` (repeatable; combine with `--stage`) |
| `--skill NAME` | Only skills with that name (repeatable) |
| `--skill PLUGIN:SKILL` | Add exactly that skill, e.g. `azure:azure-deploy` (repeatable). The [kit builder]({{ '/sdlc/' | relative_url }}#kit) writes these for you |
| `--force` | Replace skills that already exist |
| `--dry-run` | Show what would be copied |
| `--list` | List plugins (with tier) and skills |

A skills folder is flat, so a few skill names (for example `report-issue` and `telemetry` in the Power Platform
plugins) exist in more than one plugin. The script processes plugins in marketplace order, first-party first, keeps
the first copy and reports the rest as `dup`. Pass `--plugin` to choose a specific one. Plugin installs don't have
this problem because they namespace skills by plugin.

A skills folder also can't carry MCP servers. To use the MCP plugins (`mcp-azure-devops`, `mcp-terraform`,
`mcp-github`, `mcp-azure`), install them as plugins or copy their `.mcp.json` server entries into your client's MCP
configuration. See [MCP servers]({{ '/mcp/' | relative_url }}).
