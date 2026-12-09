---
title: Catalog
layout: default
nav_order: 2
has_children: true
has_toc: false
permalink: /catalog/
description: "Search every skill in the Sky Skills Marketplace."
---

# Catalog
{: .no_toc }

Every skill in the marketplace, grouped into installable plugins. Search by name,
description or tag, or filter by category.
{: .fs-6 .fw-300 }

{%- assign catalog = site.data.catalog -%}
{% if catalog %}
<div class="catalog-toolbar">
  <input type="search" class="catalog-search" id="catalog-search" placeholder="Search skills, e.g. review, postmortem, api…" aria-label="Search skills" autocomplete="off">
</div>
<div class="catalog-toolbar" role="group" aria-label="Filter by category">
  <button type="button" class="chip" data-category="" aria-pressed="true">All</button>
  {% for category in catalog.categories %}
  <button type="button" class="chip" data-category="{{ category.name }}" aria-pressed="false">{{ category.name }}</button>
  {% endfor %}
</div>
<p class="catalog-count" id="catalog-count" aria-live="polite">{{ catalog.stats.skills }} skills</p>

<ul class="card-grid" id="catalog-grid">
{% for plugin in catalog.plugins %}{% for skill in plugin.skills %}
  <li class="card" data-category="{{ plugin.category }}" data-search="{{ skill.name }} {{ skill.description | downcase | escape }} {{ plugin.name }} {{ plugin.display_name | downcase }} {{ plugin.tags | join: ' ' }} {{ plugin.category | downcase }}">
    <div class="card-meta">{{ plugin.display_name }} · {{ plugin.category }}</div>
    <h3 class="card-title"><a href="{{ skill.url | relative_url }}">{{ skill.name }}</a></h3>
    <p class="card-desc">{{ skill.description | truncate: 180 }}</p>
  </li>
{% endfor %}{% endfor %}
</ul>
<p class="catalog-empty" id="catalog-empty">No skills match. Try another search, or <a href="https://github.com/{{ catalog.repository }}/issues/new?template=skill-request.yml">request a skill</a>.</p>

## Plugins

| Plugin | Category | Version | Skills | Owner |
|:--|:--|:--|:--|:--|
{% for plugin in catalog.plugins -%}
| [{{ plugin.display_name }}]({{ plugin.url | relative_url }}) | {{ plugin.category }} | {{ plugin.version }} | {{ plugin.skills.size }} | {{ plugin.author }} |
{% endfor %}

<script src="{{ '/assets/js/catalog.js' | relative_url }}" defer></script>
{% else %}
{: .warning }
The catalog data hasn't been generated. Run `python3 scripts/catalog.py build-site` before building the site.
{% endif %}
