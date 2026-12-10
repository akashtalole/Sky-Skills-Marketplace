---
title: Sources and licences
layout: default
nav_order: 10
permalink: /sources/
description: "Where every vendored plugin comes from, the commit it is pinned to, its licence, and the official sources we link to instead of vendoring."
---

# Sources and licences
{: .no_toc }

First-party plugins are written in this repository under Apache 2.0. Everything else is **vendored**: copied from
the publisher's repository at a pinned commit by `scripts/sync_upstream.py`, with the upstream licence kept beside it
and a `.upstream.json` provenance file in the plugin folder. Hooks are stripped unless a security review keeps them.
{: .fs-6 .fw-300 }

1. TOC
{:toc}

{%- assign catalog = site.data.catalog -%}
{% if catalog and catalog.upstream %}
## Vendored sources

| Source | Publisher | Tier | Licence | Pinned commit | Plugins | Skills |
|:--|:--|:--|:--|:--|--:|--:|
{% for src in catalog.upstream.vendored %}{% assign tier = catalog.tiers | where: "id", src.tier | first -%}
| [{{ src.repo }}]({{ src.url }}) | {{ src.publisher }} | <span class="label {{ tier.css }}">{{ tier.label }}</span> | {{ src.license }} | [`{{ src.ref | slice: 0, 7 }}`]({{ src.url }}/tree/{{ src.ref }}) | {{ src.plugins.size }} | {{ src.skills }} |
{% endfor %}

### Plugins by source

{% for src in catalog.upstream.vendored %}{% assign tier = catalog.tiers | where: "id", src.tier | first %}
<details>
<summary><strong>{{ src.repo }}</strong> · {{ tier.label }} · {{ src.plugins.size }} plugin{% if src.plugins.size != 1 %}s{% endif %}</summary>
<p>{% for p in src.plugins %}<a href="{{ p.url | relative_url }}"><code>{{ p.name }}</code></a>{% unless forloop.last %} · {% endunless %}{% endfor %}</p>
</details>
{% endfor %}

{% assign noted = catalog.upstream.vendored | where_exp: "s", "s.note != ''" %}{% if noted.size > 0 %}
**Notes**

{% for src in noted %}- **{{ src.repo }}**: {{ src.note }}
{% endfor %}
{% endif %}

## Reviewed, not (fully) vendored

These official sources were reviewed but are not copied here, or only partly. Install what you need from their own
marketplace.

| Source | Why |
|:--|:--|
{% for src in catalog.upstream.link_only -%}
| [{{ src.repo }}]({{ src.url }}) | {{ src.reason }} |
{% endfor %}
{% endif %}

## How updates arrive

1. A scheduled workflow runs `python3 scripts/sync_upstream.py bump` to move every pinned commit to the upstream
   head, then `sync` to re-vendor the plugins.
2. It opens a pull request with the diff. CODEOWNERS for each vendored plugin review it like any other change:
   new skills, changed instructions, new MCP servers and licence changes.
3. Merging it publishes the update to everyone who installed the plugin.

To add a source, edit `upstream/sources.yaml` (never the vendored copies) and run:

```bash
python3 scripts/sync_upstream.py sync --only <source-id>
python3 scripts/catalog.py validate
```

## Licences

Each vendored plugin folder contains its upstream licence files. The licences in use are:

- **MIT**: most Microsoft sources, .NET Foundation, PnP and GitHub's awesome-copilot.
- **CC-BY-4.0 and MIT**: `microsoftdocs/mcp` (documentation content under CC-BY-4.0, code under MIT). Keep the
  attribution when you reuse the text.
- **MPL-2.0**: `hashicorp/agent-skills`. MPL-2.0 is file-level copyleft: if you modify a HashiCorp skill file and
  distribute it, publish your changes to that file under MPL-2.0.
