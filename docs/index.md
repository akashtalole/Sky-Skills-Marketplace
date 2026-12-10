---
title: Home
layout: default
nav_order: 1
description: "Enterprise Agent Skills for Claude Code and GitHub Copilot: persona kits for DevOps, security, developers, low-code and architects on greenfield and brownfield projects."
permalink: /
---

{%- assign catalog = site.data.catalog -%}
{%- assign repo = catalog.repository | default: "akashtalole/Sky-Skills-Marketplace" -%}
{%- assign market = catalog.marketplace.name | default: "sky-skills" -%}

<div class="hero" markdown="1">
<p class="hero-eyebrow">Enterprise Agent Skills · Claude Code · GitHub Copilot · MCP</p>

# Skills that let every team deliver on Azure faster
{: .fs-9 }

One governed marketplace of [Agent Skills](https://agentskills.io) and MCP servers for DevOps and platform engineers,
security engineers, pro-code developers, low-code makers and architects, for new builds and for the estates you
already run. Our own platform playbooks sit next to the official skills from Microsoft, HashiCorp and GitHub's
community, each with its source and licence recorded.
{: .fs-6 .fw-300 }

[Find your persona kit]({{ '/personas/' | relative_url }}){: .btn .btn-primary .fs-5 .mb-4 .mb-md-0 .mr-2 }
[See end-to-end scenarios]({{ '/scenarios/' | relative_url }}){: .btn .fs-5 .mb-4 .mb-md-0 .mr-2 }
[Explore the app lifecycle]({{ '/sdlc/' | relative_url }}){: .btn .fs-5 .mb-4 .mb-md-0 .mr-2 }
[Browse the catalog]({{ '/catalog/' | relative_url }}){: .btn .fs-5 .mb-4 .mb-md-0 .mr-2 }
[Install in 2 minutes]({{ '/install/' | relative_url }}){: .btn .fs-5 .mb-4 .mb-md-0 }
</div>

{% if catalog %}
<div class="stats">
  <div class="stat"><div class="stat-value">{{ catalog.stats.plugins }}</div><div class="stat-label">Plugins</div></div>
  <div class="stat"><div class="stat-value">{{ catalog.stats.skills }}</div><div class="stat-label">Skills</div></div>
  <div class="stat"><div class="stat-value">{{ catalog.stats.first_party_plugins }}</div><div class="stat-label">First-party plugins</div></div>
  <div class="stat"><div class="stat-value">{{ catalog.stats.sources }}</div><div class="stat-label">Upstream sources</div></div>
  <div class="stat"><div class="stat-value">{{ catalog.stats.mcp_plugins }}</div><div class="stat-label">Plugins with MCP</div></div>
  <div class="stat"><div class="stat-value">{{ catalog.stats.personas }}</div><div class="stat-label">Persona kits</div></div>
  <div class="stat"><div class="stat-value">{{ catalog.stats.scenarios }}</div><div class="stat-label">End-to-end scenarios</div></div>
  {% if catalog.sdlc %}<div class="stat"><div class="stat-value">{{ catalog.sdlc.stats.stages }}</div><div class="stat-label">Lifecycle stages mapped</div></div>{% endif %}
</div>

## Start with your persona

Each kit bundles the plugins and MCP servers a role needs, with a step-by-step greenfield and brownfield journey.

<ul class="card-grid">
{% for persona in catalog.personas %}
  <li class="card persona-card">
    <div class="persona-icon" aria-hidden="true">{{ persona.icon }}</div>
    <h3 class="card-title"><a href="{{ persona.url | relative_url }}">{{ persona.title }}</a></h3>
    <p class="card-desc">{{ persona.summary }}</p>
    <div class="card-meta">{{ persona.plugins.size }} plugins · {{ persona.mcp.size }} MCP · {{ persona.greenfield.size }} greenfield and {{ persona.brownfield.size }} brownfield steps</div>
  </li>
{% endfor %}
</ul>
{% endif %}

## Greenfield or brownfield

<div class="journey-grid">
  <div class="journey" markdown="1">
### Greenfield: idea to production in two weeks

Frame goals, record decisions, vend the landing zone, create the Azure DevOps or GitHub project as code, wire
Terraform and app pipelines with workload identity federation, threat-model, and ship a walking skeleton.

[Greenfield playbook]({{ '/playbooks/' | relative_url }}#greenfield)
  </div>
  <div class="journey journey-brownfield" markdown="1">
### Brownfield: take control of what exists

Discover read-only, assess risk, stabilise, import infrastructure into Terraform with a zero-diff gate, move
deployments onto governed pipelines, close identity gaps and plan the modernization.

[Brownfield playbook]({{ '/playbooks/' | relative_url }}#brownfield)
  </div>
</div>

{% if catalog and catalog.scenarios.size > 0 %}
## Real-world, end to end

{{ catalog.stats.scenarios }} scenarios walk through a whole enterprise programme, from landing zone to industry
agents. Every step names the skill, what to ask and the gate to pass, across {{ catalog.stats.scenario_steps }} guided steps.

<p class="approach-links">Built with{% for a in catalog.scenario_approaches %}{% if forloop.last %} and{% elsif forloop.first == false %},{% endif %} <a class="approach-tag approach-{{ a.id }}" href="{{ '/scenarios/' | relative_url }}?approach={{ a.id }}">{{ a.icon }} {{ a.scenarios.size }} {{ a.label | downcase }}</a>{% endfor %} scenarios.</p>

<ol class="program">
{% for stage in catalog.program %}
  <li class="program-stage">
    <div class="program-head"><span class="program-num">{{ stage.number }}</span><span class="program-name">{{ stage.name }}</span></div>
    <ul class="program-items">
    {% for s in stage.scenarios %}
      <li><a href="{{ s.url | relative_url }}"><span aria-hidden="true">{{ s.icon }}</span> {{ s.title }}</a> <span class="approach-dot approach-{{ s.approach }}" title="{{ s.approach_label }}">{{ s.approach_label }}</span></li>
    {% endfor %}
    </ul>
  </li>
{% endfor %}
</ol>

[Explore all scenarios]({{ '/scenarios/' | relative_url }}){: .btn .btn-outline }
{% endif %}

{% if catalog and catalog.sdlc %}
## Across the app lifecycle

The same skills, arranged by the stage of the application lifecycle they carry, for pro-code apps, low-code apps,
AI agents, data platforms and the infrastructure underneath. Select a stage to explore its skills, exit checklist and
the scenario phases that use it, then build a kit to install.

<ol class="lifecycle-strip">
{% for st in catalog.sdlc.stages %}
  <li class="is-on"><a href="{{ st.url | relative_url }}" title="{{ st.question }}"><span class="ls-icon" aria-hidden="true">{{ st.icon }}</span><span class="ls-name">{{ st.name }}</span><span class="ls-count">{{ st.skill_count }}</span></a></li>
{% endfor %}
</ol>

[Explore the app lifecycle]({{ '/sdlc/' | relative_url }}){: .btn .btn-outline }
{% endif %}

## Quick start

Add the marketplace once, then install a plugin or a whole persona kit.

**Claude Code**

```bash
claude plugin marketplace add {{ repo }}
claude plugin install terraform-platform@{{ market }}
```

**GitHub Copilot CLI**

```bash
copilot plugin marketplace add {{ repo }}
copilot plugin install terraform-platform@{{ market }}
```

Using VS Code, the Copilot coding agent or a managed rollout? See [Install]({{ '/install/' | relative_url }})
and [Enterprise rollout]({{ '/enterprise/' | relative_url }}).

{% if catalog %}
## Built here: first-party plugins

Written and owned by our platform, security, developer, business-applications and architecture teams. They encode
how we build: Terraform pipelines, Azure DevOps repos and boards, landing zones, supply-chain security and ALM.

<ul class="card-grid">
{% for plugin in catalog.plugins %}{% if plugin.tier == "first-party" %}
  <li class="card">
    <div class="card-meta">{{ plugin.category }} · {{ plugin.skill_count }} skill{% if plugin.skill_count != 1 %}s{% endif %}{% if plugin.mcp %} · <span class="mcp-badge">MCP</span>{% endif %}</div>
    <h3 class="card-title"><a href="{{ plugin.url | relative_url }}">{{ plugin.display_name }}</a></h3>
    <p class="card-desc">{{ plugin.description | truncate: 180 }}</p>
  </li>
{% endif %}{% endfor %}
</ul>

## Trust tiers

Every plugin carries a tier so you can decide what to enable organization-wide and what to review first.

| Tier | Plugins | What it means |
|:--|:--|:--|
{% for tier in catalog.tiers -%}
| <span class="label {{ tier.css }}">{{ tier.label }}</span> | {{ tier.plugins }} | {{ tier.description }} |
{% endfor %}

Vendored plugins are copied from their upstream repositories at a pinned commit, with hooks removed and a
provenance file alongside. See [Sources and licences]({{ '/sources/' | relative_url }}).
{% else %}
{: .warning }
The catalog data hasn't been generated. Run `python3 scripts/catalog.py build-site` before building the site.
{% endif %}

## Why a marketplace?

<ul class="card-grid features">
  <li class="card"><h3 class="card-title">Write once, run in both agents</h3><p class="card-desc">Every skill uses the open Agent Skills format, so the same <code>SKILL.md</code> works in Claude Code and GitHub Copilot.</p></li>
  <li class="card"><h3 class="card-title">Governed like code</h3><p class="card-desc">Skills arrive by pull request, are reviewed by their owning team through CODEOWNERS, and are checked by CI before they reach anyone's agent.</p></li>
  <li class="card"><h3 class="card-title">Upstream, pinned and traceable</h3><p class="card-desc">Official Microsoft and HashiCorp skills are vendored at a pinned commit with their licence, and a scheduled job proposes updates by pull request.</p></li>
  <li class="card"><h3 class="card-title">Centrally rolled out</h3><p class="card-desc">Managed settings pre-register the marketplace, turn on persona kits and block tiers you have not approved.</p></li>
</ul>
