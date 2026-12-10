---
title: App lifecycle
layout: default
nav_order: 4
has_toc: false
permalink: /sdlc/
description: "Interactive map of the enterprise application lifecycle: which skills to use at each stage, for pro-code, low-code, agents, data and platform work, with exit checklists and a kit builder."
---

# App lifecycle
{: .no_toc }

Every enterprise app goes through the same eight stages, whether it is a .NET API, a Power Apps solution, a Copilot
Studio agent, a Fabric lakehouse or the platform underneath them. Pick the kind of app you are building, select a
stage, and see the skills that carry it, the scenarios that use them, and the checklist that ends the stage.
{: .fs-6 .fw-300 }

{% assign catalog = site.data.catalog %}
{% if catalog and catalog.sdlc %}
{% assign sdlc = catalog.sdlc %}

<div class="stats">
  <div class="stat"><div class="stat-value">{{ sdlc.stats.stages }}</div><div class="stat-label">lifecycle stages</div></div>
  <div class="stat"><div class="stat-value">{{ sdlc.stats.tracks }}</div><div class="stat-label">app tracks</div></div>
  <div class="stat"><div class="stat-value">{{ sdlc.stats.skills }}</div><div class="stat-label">skills mapped</div></div>
  <div class="stat"><div class="stat-value">{{ sdlc.stats.phases }}</div><div class="stat-label">scenario phases</div></div>
</div>

<div class="sdlc-app" id="sdlc-app" data-base="{{ site.baseurl }}" hidden>

<h2 id="explore">Explore the lifecycle</h2>

<p>Choose a track, then select a stage on the wheel. Use the arrow keys to move between stages. The shading shows how
many skills the stage has for the chosen track.</p>

<div class="sdlc-tracks" id="sdlc-tracks" role="group" aria-label="App track"></div>
<div class="sdlc-explorer">
  <div class="sdlc-wheel-wrap"><svg class="sdlc-wheel" id="sdlc-wheel" viewBox="0 0 360 360" role="group" aria-label="Lifecycle stages"></svg></div>
  <section class="sdlc-intro" id="sdlc-intro" aria-live="polite"></section>
</div>
<section class="sdlc-panel" id="sdlc-panel"></section>

<h2 id="coverage">Where the work happens</h2>

<p>Each scenario phase sits in one stage. Select a cell to list its phases, or a column heading to open that stage
in the explorer. Filter by build approach to compare where low-code and pro-code work spends its effort.</p>

<div class="sdlc-approach" id="sdlc-approach" role="group" aria-label="Filter the heatmaps by build approach"></div>

<h3 id="coverage-scenarios">Scenarios by stage</h3>
<p class="matrix-legend">Numbers are guided steps; darker cells have more. Phases done by business users, such as
nurses or planners using a finished app, are counted on the right.</p>
<div id="sdlc-coverage"></div>

<h3 id="coverage-leads">Who leads each stage</h3>
<p class="matrix-legend">Numbers are scenario phases each persona leads in that stage.</p>
<div id="sdlc-leads"></div>

<h2 id="kit">Build your kit</h2>

<p>Add skills from the explorer, or start from a whole track. The commands below update as you go: install the
plugins in Claude Code or the GitHub Copilot CLI, or copy just the skills into any agent's skills folder. Your kit is
kept in this browser, and the share link carries it to someone else.</p>

<div class="sdlc-kit" id="sdlc-kit"></div>

</div>

<noscript><p class="label label-yellow">Turn on JavaScript for the interactive explorer. The full reference is below.</p></noscript>

## Stage reference

The same map as a list, one stage per section. Skills marked Community or Vendor come from upstream sources; see
[trust tiers]({{ '/sources/' | relative_url }}).

{% for st in sdlc.stages %}
<details class="stage-ref" id="ref-{{ st.id }}">
<summary><span class="stage-ref-num">{{ st.number }}</span> <span aria-hidden="true">{{ st.icon }}</span> <strong>{{ st.name }}</strong> <span class="stage-ref-q">{{ st.question }}</span></summary>
<p>{{ st.summary }}</p>
<p><span class="step-k">Leads</span> {% for p in st.personas %}<a class="label" href="{{ p.url | relative_url }}">{{ p.icon }} {{ p.title }}</a> {% endfor %}</p>
<p class="phase-gate"><span class="step-k">Gate</span> <span>{{ st.gate }}</span></p>
<table class="stage-ref-table">
<thead><tr><th>Track</th><th>Skill</th><th>Use it to</th></tr></thead>
<tbody>
{%- for t in sdlc.tracks -%}
{%- assign items = st.skills | where: "track", t.id -%}
{%- for s in items %}
<tr><td>{% if forloop.first %}{{ t.icon }} {{ t.name }}{% endif %}</td><td><a href="{{ s.url | relative_url }}"><code>{{ s.ref }}</code></a>{% unless s.tier == "first-party" %} <span class="label {% if s.tier == 'community' %}label-yellow{% else %}label-blue{% endif %}">{{ s.tier_label }}</span>{% endunless %}</td><td>{{ s.use | escape }}</td></tr>
{%- endfor -%}
{%- endfor %}
</tbody>
</table>
</details>
{% endfor %}

## Install by stage or track

`install-skills.sh` reads the same map, so you can install the skills for a stage, a track, or both, without the
plugin marketplace:

```bash
./scripts/install-skills.sh --target copilot --track low-code              # every stage, low-code apps
./scripts/install-skills.sh --target claude --stage test --stage secure    # two stages, every track
./scripts/install-skills.sh --target agents --stage build --track agents   # one stage of one track
```

Want to change the map for your organisation? Edit [`sdlc.yml`](https://github.com/{{ catalog.repository }}/blob/{{ catalog.branch }}/sdlc.yml)
and open a pull request; see [Publish a skill]({{ '/contributing/' | relative_url }}#map-skills-to-the-lifecycle).

<script type="application/json" id="sdlc-data">{{ catalog.sdlc_json }}</script>
<script src="{{ '/assets/js/sdlc.js' | relative_url }}" defer></script>
{% else %}
{: .warning }
The catalog data hasn't been generated. Run `python3 scripts/catalog.py build-site` before building the site.
{% endif %}
