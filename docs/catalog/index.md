---
title: Catalog
layout: default
nav_order: 3
has_children: true
has_toc: false
permalink: /catalog/
description: "Search every plugin and skill in the Sky Skills Marketplace by persona, category and trust tier."
---

# Catalog
{: .no_toc }

Every plugin in the marketplace, with every skill inside it. Search by what you need to do, then narrow by
category, persona or trust tier.
{: .fs-6 .fw-300 }

{%- assign catalog = site.data.catalog -%}
{% if catalog %}
<div class="catalog-toolbar">
  <input type="search" class="catalog-search" id="catalog-search" placeholder="Search plugins and skills, e.g. terraform import, threat model, solution alm…" aria-label="Search plugins and skills" autocomplete="off">
</div>
<div class="catalog-toolbar">
  <label class="catalog-filter">Persona
    <select id="filter-persona" class="catalog-select">
      <option value="">All personas</option>
      {% for persona in catalog.personas %}<option value="{{ persona.id }}">{{ persona.title }}</option>{% endfor %}
    </select>
  </label>
  <label class="catalog-filter">Trust tier
    <select id="filter-tier" class="catalog-select">
      <option value="">All tiers</option>
      {% for tier in catalog.tiers %}<option value="{{ tier.id }}">{{ tier.label }} ({{ tier.plugins }})</option>{% endfor %}
    </select>
  </label>
  <label class="catalog-filter catalog-check"><input type="checkbox" id="filter-mcp"> Includes MCP servers</label>
</div>
<div class="catalog-toolbar" role="group" aria-label="Filter by category">
  <button type="button" class="chip" data-category="" aria-pressed="true">All</button>
  {% for category in catalog.categories %}{% if category.plugins > 0 %}
  <button type="button" class="chip" data-category="{{ category.name }}" aria-pressed="false">{{ category.name }} <span class="chip-count">{{ category.plugins }}</span></button>
  {% endif %}{% endfor %}
</div>
<p class="catalog-count" id="catalog-count" aria-live="polite">{{ catalog.stats.plugins }} plugins · {{ catalog.stats.skills }} skills</p>

<div id="skill-results" class="skill-results" hidden>
  <p class="skill-results-heading" id="skill-results-heading">Matching skills</p>
  <ul id="skill-results-list"></ul>
</div>

<ul class="card-grid" id="catalog-grid">
{% for plugin in catalog.plugins %}{% assign tier = catalog.tiers | where: "id", plugin.tier | first %}
  <li class="card" data-name="{{ plugin.name }}" data-category="{{ plugin.category }}" data-tier="{{ plugin.tier }}" data-personas="{{ plugin.personas | join: ' ' }}" data-mcp="{{ plugin.mcp }}" data-search="{{ plugin.name }} {{ plugin.display_name | downcase | escape }} {{ plugin.description | downcase | escape }} {{ plugin.tags | join: ' ' | downcase }} {{ plugin.category | downcase | escape }} {{ plugin.publisher | downcase | escape }} {% for skill in plugin.skills %}{{ skill.name }} {% endfor %}">
    <div class="card-meta"><span class="label {{ tier.css }}">{{ tier.label }}</span> {{ plugin.category }} · {{ plugin.skill_count }} skill{% if plugin.skill_count != 1 %}s{% endif %}{% if plugin.mcp %} · <span class="mcp-badge" title="Starts one or more MCP servers">MCP</span>{% endif %}</div>
    <h3 class="card-title"><a href="{{ plugin.url | relative_url }}">{{ plugin.display_name }}</a></h3>
    <p class="card-desc">{{ plugin.description | truncate: 200 }}</p>
    <div class="card-tags">{% for skill in plugin.skills limit: 5 %}<span class="tag">{{ skill.name }}</span>{% endfor %}{% if plugin.skill_count > 5 %}<span class="tag tag-more">+{{ plugin.skill_count | minus: 5 }} more</span>{% endif %}</div>
  </li>
{% endfor %}
</ul>
<p class="catalog-empty" id="catalog-empty">Nothing matches. Clear a filter, try another search, or <a href="https://github.com/{{ catalog.repository }}/issues/new?template=skill-request.yml">request a skill</a>.</p>

<script src="{{ '/assets/js/catalog.js' | relative_url }}" data-index="{{ '/assets/data/search-index.json' | relative_url }}" data-baseurl="{{ site.baseurl }}" defer></script>
{% else %}
{: .warning }
The catalog data hasn't been generated. Run `python3 scripts/catalog.py build-site` before building the site.
{% endif %}
