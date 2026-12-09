---
title: Claude Code
parent: Install
nav_order: 1
permalink: /install/claude-code/
description: "Add the Sky Skills marketplace to Claude Code and install plugins."
---

{%- assign repo = site.data.catalog.repository | default: "akashtalole/Sky-Skills-Marketplace" -%}
{%- assign market = site.data.catalog.marketplace.name | default: "sky-skills" -%}

# Claude Code
{: .no_toc }

<details open markdown="block">
  <summary>On this page</summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

## Add the marketplace and install a plugin

<ol class="steps" markdown="1">
<li markdown="1">
**Add the marketplace.** In a Claude Code session:

```text
/plugin marketplace add {{ repo }}
```

Or from your shell:

```bash
claude plugin marketplace add {{ repo }}
```
</li>
<li markdown="1">
**Browse and install.** Run `/plugin` to open the plugin manager and browse the
**{{ market }}** marketplace, or install a plugin directly:

```text
/plugin install engineering-standards@{{ market }}
```
</li>
<li markdown="1">
**Use it.** Claude loads a skill on its own when your request matches the skill's
description. You can also call one explicitly with `/<plugin>:<skill>`, for
example `/engineering-standards:code-review`.
</li>
</ol>

## Install for your whole team

To share plugins with everyone who works in a repository, install them at project
scope. This records the marketplace and plugin in `.claude/settings.json`, which you
commit:

```bash
claude plugin install engineering-standards@{{ market }} --scope project
```

The committed settings look like this:

```json
{
  "extraKnownMarketplaces": {
    "{{ market }}": {
      "source": { "source": "github", "repo": "{{ repo }}" }
    }
  },
  "enabledPlugins": {
    "engineering-standards@{{ market }}": true
  }
}
```

Teammates are prompted to install the marketplace and plugins when they trust the
folder.

## Stay up to date

A plugin update reaches you only when its owners bump the plugin's `version`.
Background auto-update is **off** by default for third-party marketplaces:

- Turn it on under **Marketplaces** in `/plugin`, or
- Update manually with `/plugin marketplace update {{ market }}`, then
  `claude plugin update <plugin>@{{ market }}`.

Administrators can turn on auto-update for everyone. See
[Enterprise rollout]({{ '/enterprise/' | relative_url }}).

## Pin a version

To stay on a release tag instead of following `main`, append `#<ref>` when you add
the marketplace:

```text
/plugin marketplace add {{ repo }}#v1.0.0
```

## Private or internal repositories

If your organization hosts this marketplace in a private repository, Claude Code
clones it with **your existing git credentials**. It has no token of its own.

- **SSH**: a GitHub SSH key loaded in your agent works as-is.
- **HTTPS**: store a credential first, e.g. `gh auth login` then `gh auth setup-git`.
  Set `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1` if your machine has no GitHub SSH key.

## Try a plugin without installing it

Load a plugin straight from a clone of this repository for one session:

```bash
git clone https://github.com/{{ repo }}.git
claude --plugin-dir ./{{ repo | split: '/' | last }}/plugins/engineering-standards
```

## Remove

```text
/plugin uninstall engineering-standards@{{ market }}
/plugin marketplace remove {{ market }}
```
