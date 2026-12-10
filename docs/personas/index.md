---
title: Personas
layout: default
nav_order: 2
has_children: true
has_toc: false
permalink: /personas/
description: "Persona kits: the plugins, MCP servers and greenfield and brownfield journeys for each role."
---

# Persona kits
{: .no_toc }

Pick your role to get the plugins and MCP servers to install, the managed-settings snippet to roll them out, and a
step-by-step journey for greenfield (new) and brownfield (existing) work. Every step links to the skill that does it.
{: .fs-6 .fw-300 }

{%- assign catalog = site.data.catalog -%}
{% if catalog %}
<ul class="card-grid">
{% for persona in catalog.personas %}
  <li class="card persona-card">
    <div class="persona-icon" aria-hidden="true">{{ persona.icon }}</div>
    <h3 class="card-title"><a href="{{ persona.url | relative_url }}">{{ persona.title }}</a></h3>
    <p class="card-desc">{{ persona.summary }}</p>
    <div class="card-tags">{% for p in persona.plugins limit: 4 %}<span class="tag">{{ p.name }}</span>{% endfor %}{% if persona.plugins.size > 4 %}<span class="tag tag-more">+{{ persona.plugins.size | minus: 4 }} more</span>{% endif %}</div>
  </li>
{% endfor %}
</ul>

## Which kit do I need?

| If you mostly… | Start with |
|:--|:--|
{% for persona in catalog.personas -%}
| {{ persona.summary }} | [{{ persona.title }}]({{ persona.url | relative_url }}) |
{% endfor %}

Kits overlap on purpose: a platform engineer and an architect both get `terraform-platform`. Installing two kits
installs each plugin once.
{% else %}
{: .warning }
The catalog data hasn't been generated. Run `python3 scripts/catalog.py build-site` before building the site.
{% endif %}
