---
title: Home
layout: default
nav_order: 1
description: "The enterprise catalog of Agent Skills for Claude Code and GitHub Copilot."
permalink: /
---

{%- assign catalog = site.data.catalog -%}
{%- assign repo = catalog.repository | default: "akashtalole/Sky-Skills-Marketplace" -%}
{%- assign market = catalog.marketplace.name | default: "sky-skills" -%}

<div class="hero" markdown="1">
<p class="hero-eyebrow">Enterprise Agent Skills · Claude Code · GitHub Copilot</p>

# One catalog of trusted skills for every coding agent
{: .fs-9 }

Sky Skills Marketplace is where our teams publish, review and install
[Agent Skills](https://agentskills.io): packaged instructions, checklists and templates
that teach Claude Code and GitHub Copilot to work the way we do.
{: .fs-6 .fw-300 }

[Browse the catalog]({{ '/catalog/' | relative_url }}){: .btn .btn-primary .fs-5 .mb-4 .mb-md-0 .mr-2 }
[Install in 2 minutes]({{ '/install/' | relative_url }}){: .btn .fs-5 .mb-4 .mb-md-0 .mr-2 }
[Publish a skill]({{ '/contributing/' | relative_url }}){: .btn .fs-5 .mb-4 .mb-md-0 }
</div>

{% if catalog %}
<div class="stats">
  <div class="stat"><div class="stat-value">{{ catalog.stats.plugins }}</div><div class="stat-label">Plugins</div></div>
  <div class="stat"><div class="stat-value">{{ catalog.stats.skills }}</div><div class="stat-label">Skills</div></div>
  <div class="stat"><div class="stat-value">{{ catalog.stats.categories }}</div><div class="stat-label">Categories</div></div>
  <div class="stat"><div class="stat-value">2</div><div class="stat-label">Agents supported</div></div>
</div>
{% endif %}

## Quick start

Add the marketplace once, then install any plugin from it.

**Claude Code**

```bash
/plugin marketplace add {{ repo }}
/plugin install engineering-standards@{{ market }}
```

**GitHub Copilot CLI**

```bash
copilot plugin marketplace add {{ repo }}
copilot plugin install engineering-standards@{{ market }}
```

Using VS Code, the Copilot coding agent or a managed rollout? See [Install]({{ '/install/' | relative_url }})
and [Enterprise rollout]({{ '/enterprise/' | relative_url }}).

## Plugins

{% if catalog %}
<ul class="card-grid">
{% for plugin in catalog.plugins %}
  <li class="card">
    <div class="card-meta">{{ plugin.category }} · v{{ plugin.version }} · {{ plugin.skills.size }} skill{% if plugin.skills.size != 1 %}s{% endif %}</div>
    <h3 class="card-title"><a href="{{ plugin.url | relative_url }}">{{ plugin.display_name }}</a></h3>
    <p class="card-desc">{{ plugin.description }}</p>
    <div class="card-tags">{% for skill in plugin.skills %}<span class="tag">{{ skill.name }}</span>{% endfor %}</div>
  </li>
{% endfor %}
</ul>
{% else %}
{: .warning }
The catalog data hasn't been generated. Run `python3 scripts/catalog.py build-site` before building the site.
{% endif %}

## Why a marketplace?

<ul class="card-grid features">
  <li class="card"><h3 class="card-title">Write once, run in both agents</h3><p class="card-desc">Every skill uses the open Agent Skills format, so the same <code>SKILL.md</code> works in Claude Code and GitHub Copilot.</p></li>
  <li class="card"><h3 class="card-title">Governed like code</h3><p class="card-desc">Skills arrive by pull request, are reviewed by their owning team through CODEOWNERS, and are checked by CI before they reach anyone's agent.</p></li>
  <li class="card"><h3 class="card-title">Versioned and pinnable</h3><p class="card-desc">Plugins follow semantic versioning, and CI refuses changes without a version bump. Regulated teams can pin a release tag.</p></li>
  <li class="card"><h3 class="card-title">Centrally rolled out</h3><p class="card-desc">Managed settings pre-register the marketplace, turn on required plugins and keep everyone up to date.</p></li>
</ul>
