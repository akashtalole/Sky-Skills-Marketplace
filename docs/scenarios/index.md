---
title: Scenarios
layout: default
nav_order: 3
has_children: true
has_toc: false
permalink: /scenarios/
description: "End-to-end enterprise scenarios: real-world programmes walked through phase by phase, with the skill, prompt, output and gate for every step."
---

# End-to-end scenarios
{: .no_toc }

Real-world enterprise programmes, walked through from the first conversation to production and operations. Each
scenario names who leads every phase, the skill to use at each step, an example of what to ask, what you get back
and the gate that has to pass before moving on.
{: .fs-6 .fw-300 }

{%- assign catalog = site.data.catalog -%}
{% if catalog and catalog.scenarios.size > 0 %}
<div class="stats">
  <div class="stat"><div class="stat-value">{{ catalog.stats.scenarios }}</div><div class="stat-label">scenarios</div></div>
  <div class="stat"><div class="stat-value">{{ catalog.stats.scenario_steps }}</div><div class="stat-label">guided steps</div></div>
  <div class="stat"><div class="stat-value">{{ catalog.program.size }}</div><div class="stat-label">programme stages</div></div>
  <div class="stat"><div class="stat-value">{{ catalog.scenario_industries.size }}</div><div class="stat-label">industries</div></div>
</div>

{: .note }
Scenarios are reference designs built from the skills in this marketplace. The organisations, numbers and systems in
them are illustrative, and the success measures are what to track, not reported results. Every skill reference is
checked by `scripts/catalog.py validate` on each pull request, so a scenario never points at a skill that has gone.

## The end-to-end programme

Most enterprises run these as one programme. Start with the foundation, make secure delivery the default, then
modernise, build and run. Industry scenarios can start at any time once the guardrails are in place.

<ol class="program">
{% for stage in catalog.program %}
  <li class="program-stage">
    <div class="program-head"><span class="program-num">{{ stage.number }}</span><span class="program-name">{{ stage.name }}</span></div>
    <p class="program-desc">{{ stage.description }}</p>
    <ul class="program-items">
    {% for s in stage.scenarios %}
      <li><a href="{{ s.url | relative_url }}"><span aria-hidden="true">{{ s.icon }}</span> {{ s.title }}</a> <span class="approach-dot approach-{{ s.approach }}" title="{{ s.approach_label }}">{{ s.approach_label }}</span></li>
    {% endfor %}
    </ul>
  </li>
{% endfor %}
</ol>

## Low-code, pro-code or fusion

Every scenario says how its solution is built. Low-code scenarios are led by makers with Power Platform, Copilot
Studio or ready-made skills; pro-code scenarios by developers writing code and infrastructure; fusion scenarios put
makers and developers on one solution. Select an approach to filter the scenarios below.

<div class="approach-split" role="group" aria-label="Scenarios by build approach">
{% for a in catalog.scenario_approaches %}{% if a.scenarios.size > 0 %}
  <button type="button" class="approach-seg approach-{{ a.id }}" data-approach-pick="{{ a.id }}" style="flex-grow: {{ a.scenarios.size }}" aria-pressed="false">
    <span class="approach-seg-label">{{ a.icon }} {{ a.label }}</span> <span class="approach-seg-count">{{ a.scenarios.size }}</span>
  </button>
{% endif %}{% endfor %}
</div>

<div class="approach-columns">
{% for a in catalog.scenario_approaches %}
  <section class="approach-col approach-{{ a.id }}" aria-labelledby="approach-{{ a.id }}">
    <h3 id="approach-{{ a.id }}"><button type="button" class="approach-pick" data-approach-pick="{{ a.id }}" aria-pressed="false">{{ a.icon }} {{ a.label }} <span class="approach-count">{{ a.scenarios.size }}</span></button></h3>
    <p class="approach-desc">{{ a.description }}</p>
    <ul class="approach-list">
    {% for s in a.scenarios %}
      <li><a href="{{ s.url | relative_url }}"><span aria-hidden="true">{{ s.icon }}</span> {{ s.title }}</a> <span class="approach-meta">{{ s.type_label }} · {{ s.industry }} · {{ s.step_count }} steps</span></li>
    {% endfor %}
    </ul>
  </section>
{% endfor %}
</div>

## Find a scenario

<div class="catalog-toolbar">
  <input type="search" class="catalog-search" id="scenario-search" placeholder="Search scenarios, e.g. landing zone, InfoPath, prior authorisation…" aria-label="Search scenarios" autocomplete="off">
</div>
<div class="catalog-toolbar">
  <label class="catalog-filter">Persona
    <select id="scenario-persona" class="catalog-select">
      <option value="">All personas</option>
      {% for persona in catalog.personas %}<option value="{{ persona.id }}">{{ persona.title }}</option>{% endfor %}
    </select>
  </label>
  <label class="catalog-filter">Type
    <select id="scenario-type" class="catalog-select">
      <option value="">Greenfield and brownfield</option>
      {% for t in catalog.scenario_types %}<option value="{{ t.id }}">{{ t.label }}</option>{% endfor %}
    </select>
  </label>
  <label class="catalog-filter">Approach
    <select id="scenario-approach" class="catalog-select">
      <option value="">Low-code, pro-code and fusion</option>
      {% for a in catalog.scenario_approaches %}<option value="{{ a.id }}">{{ a.label }}</option>{% endfor %}
    </select>
  </label>
  <label class="catalog-filter">Industry
    <select id="scenario-industry" class="catalog-select">
      <option value="">All industries</option>
      {% for industry in catalog.scenario_industries %}<option value="{{ industry }}">{{ industry }}</option>{% endfor %}
    </select>
  </label>
</div>
<p class="catalog-count" id="scenario-count" aria-live="polite">{{ catalog.scenarios.size }} scenarios</p>

<ul class="card-grid scenario-grid" id="scenario-grid">
{% for s in catalog.scenarios %}
  {%- capture search -%}{{ s.title }} {{ s.summary }} {{ s.industry }} {{ s.type_label }} {{ s.approach_label }}{% for p in s.phases %} {{ p.name }}{% for st in p.steps %} {{ st.skill }} {{ st.plugin }}{% endfor %}{% endfor %}{%- endcapture -%}
  <li class="card scenario-card" data-personas="{{ s.persona_ids | join: ' ' }}" data-type="{{ s.type }}" data-approach="{{ s.approach }}" data-industry="{{ s.industry }}" data-search="{{ search | downcase | escape }}">
    <div class="card-meta"><span class="label {{ s.type_css }}">{{ s.type_label }}</span> <span class="approach-tag approach-{{ s.approach }}">{{ s.approach_icon }} {{ s.approach_label }}</span> {{ s.industry }}</div>
    <h3 class="card-title"><a href="{{ s.url | relative_url }}"><span aria-hidden="true">{{ s.icon }}</span> {{ s.title }}</a></h3>
    <p class="card-desc">{{ s.summary }}</p>
    <div class="card-tags">{% for p in s.personas %}<span class="tag">{{ p.title }}</span>{% endfor %}</div>
    <div class="scenario-card-foot">{{ s.phase_count }} phases · {{ s.step_count }} steps · {{ s.skill_count }} skills</div>
  </li>
{% endfor %}
</ul>
<p class="catalog-empty" id="scenario-empty">No scenario matches. Clear a filter or try another word.</p>

## All scenarios at a glance

| Scenario | Type | Approach | Industry | Personas | Steps |
|:--|:--|:--|:--|:--|--:|
{% for s in catalog.scenarios -%}
| [{{ s.title }}]({{ s.url | relative_url }}) | {{ s.type_label }} | {{ s.approach_icon }} {{ s.approach_label }} | {{ s.industry }} | {% for p in s.personas %}{{ p.title }}{% unless forloop.last %}, {% endunless %}{% endfor %} | {{ s.step_count }} |
{% endfor %}

## How to use a scenario

1. **Install the kit.** Each scenario page has the plugin install commands, and
   `./scripts/install-skills.sh --scenario <id>` installs only the skills it uses.
2. **Follow the phases in order.** Use the example prompts as a starting point and replace the names and numbers
   with your own.
3. **Respect the gates.** A gate is the evidence that lets the next phase start, such as a clean plan, signed-off
   findings or a passing evaluation. Agents draft; people pass gates.
4. **Track the measures.** Each scenario ends with the measures that show it worked, and the guardrails to keep in
   place.

Want a scenario for your own programme? Add it to [`scenarios.yml`](https://github.com/{{ catalog.repository }}/blob/{{ catalog.branch }}/scenarios.yml)
and open a pull request; see [Publish a skill]({{ '/contributing/' | relative_url }}#add-a-scenario).

<script src="{{ '/assets/js/scenarios.js' | relative_url }}" defer></script>
{% else %}
{: .warning }
The catalog data hasn't been generated. Run `python3 scripts/catalog.py build-site` before building the site.
{% endif %}
