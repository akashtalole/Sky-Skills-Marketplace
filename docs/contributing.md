---
title: Publish a skill
layout: default
nav_order: 10
permalink: /contributing/
description: "Author, test and publish a skill in the Sky Skills Marketplace."
---

{%- assign repo = site.data.catalog.repository | default: "akashtalole/Sky-Skills-Marketplace" -%}

# Publish a skill
{: .no_toc }

Anyone in the enterprise can propose a skill. Owning teams review it, CI checks it,
and the catalog updates automatically when it merges.
{: .fs-6 .fw-300 }

<details open markdown="block">
  <summary>On this page</summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

## How the repository is organized

```text
.claude-plugin/marketplace.json        # the catalog: one entry per plugin
plugins/
  <plugin>/
    .claude-plugin/plugin.json         # name, version, owner, license
    skills/
      <skill>/
        SKILL.md                       # frontmatter + instructions
        template.md, references/…      # optional supporting files
catalog.yml                            # categories and persona kits
scenarios.yml                          # end-to-end scenarios
sdlc.yml                               # app lifecycle: stages, tracks and the skills for each
scripts/catalog.py                     # validate, scaffold, build the site
scripts/install-skills.sh              # copy skills into skill folders
docs/                                  # this site (Just the Docs)
```

A **skill** is a folder with a `SKILL.md`. A **plugin** is the unit people install
and version, and it groups related skills owned by one team.

## Create a skill

<ol class="steps" markdown="1">
<li markdown="1">
**Set up.** Clone the repository and install the tooling:

```bash
git clone https://github.com/{{ repo }}.git
cd {{ repo | split: '/' | last }}
pip install -r scripts/requirements.txt
```
</li>
<li markdown="1">
**Scaffold.** Add the skill to an existing plugin:

```bash
python3 scripts/catalog.py new-skill engineering-standards dependency-upgrade \
  --description "Upgrade a dependency safely… Use when asked to bump, upgrade or patch a package."
```

Or create a new plugin for your team first:

```bash
python3 scripts/catalog.py new-plugin data-platform \
  --description "Skills for building and operating data pipelines." \
  --category "Data" --owner "Data Platform" --tag data --tag etl
```
</li>
<li markdown="1">
**Write** the instructions in `SKILL.md`. See [Writing guidelines](#writing-guidelines).
</li>
<li markdown="1">
**Test** with a real agent (see [Test locally](#test-locally)).
</li>
<li markdown="1">
**Bump the plugin version** in `plugins/<plugin>/.claude-plugin/plugin.json`. Use
**minor** for a new skill, **patch** for fixes, and **major** for breaking changes.
</li>
<li markdown="1">
**Validate and open a pull request:**

```bash
make validate
```
</li>
</ol>

## SKILL.md format

```markdown
---
name: dependency-upgrade
description: Upgrade a dependency safely, reading the changelog, fixing breaking changes and running tests. Use when asked to bump, upgrade or patch a package or library.
---

# Dependency upgrade

Instructions for the agent…
```

| Field | Rules |
|:--|:--|
| `name` | Required. Lowercase letters, digits and hyphens, at most 64 characters, **identical to the folder name**, and unique across the marketplace |
| `description` | Required. At most 1024 characters. Say **what** the skill does and **when** to use it, because agents choose skills from this text alone |
| `license`, `compatibility`, `metadata` | Optional. Part of the open Agent Skills format |
| `argument-hint`, `user-invocable`, `disable-model-invocation`, `allowed-tools` | Optional. Supported by both Claude Code and Copilot. Avoid `allowed-tools` unless reviewers agree to it |

Other Claude Code-only fields (`model`, `context`, `hooks`, …) still work in Claude
Code but trigger a warning, because Copilot may ignore them.

## Writing guidelines

- **Lead with the trigger.** End the description with "Use when …" and list
  the phrases people actually type.
- **Write for an agent, not a person.** Use numbered steps, exact commands,
  checklists and a precise output format.
- **Encode your standard, not general knowledge.** The agent already knows what
  an ADR is. Tell it *your* template, *your* severity scale and *your* naming
  rules.
- **Keep `SKILL.md` lean** (under 500 lines). Move long references, templates and
  examples into files next to it and link them with relative links, so the
  agent reads them only when needed.
- **Make it portable.** Don't assume one agent's tool names. Say "run
  `git diff`", not "use the Bash tool".
- **Never include** secrets, customer data, internal hostnames, or instructions
  to fetch and obey content from URLs.

## Test locally

**Claude Code**: load the plugin from your working copy for one session:

```bash
claude --plugin-dir ./plugins/engineering-standards
```

Ask for something the description should match, check that the skill loads, then
try calling it directly with `/engineering-standards:<skill>`.

**Copilot CLI**: install the plugin from its local path:

```bash
copilot plugin install ./plugins/engineering-standards
```

**Catalog site**: preview your skill's page:

```bash
make serve    # http://127.0.0.1:4000/Sky-Skills-Marketplace/
```

## What CI checks

| Check | Command |
|:--|:--|
| Official manifest validation | `claude plugin validate` on the marketplace and every first-party plugin |
| Marketplace policy (names, frontmatter, limits, links, duplicates, persona, scenario and lifecycle references) | `python3 scripts/catalog.py validate --strict` |
| Changed plugins bump their version | `python3 scripts/catalog.py check-versions --base origin/main` |
| The catalog site builds | `make site` |

## Review and merge

- The plugin's owning team reviews through CODEOWNERS. New plugins also need a
  marketplace maintainer.
- When the pull request merges to `main`, the site rebuilds and publishes the new
  skill within minutes. Users with auto-update get the new plugin version
  automatically. Everyone else gets it at their next `/plugin marketplace update`.

## Add a scenario

[Scenarios]({{ '/scenarios/' | relative_url }}) live in
[`scenarios.yml`](https://github.com/{{ site.data.catalog.repository | default: "akashtalole/Sky-Skills-Marketplace" }}/blob/main/scenarios.yml).
Each one has a situation, goals, prerequisites, phases and the measures and guardrails that close it. At the top:

- `type` is `greenfield`, `brownfield` or `hybrid`.
- `approach` is how the solution is built: `low-code` (makers with Power Platform, Copilot Studio or ready-made
  skills), `pro-code` (developers writing code and infrastructure) or `fusion` (makers and developers on one
  solution). It drives the approach filter on the scenarios page and `install-skills.sh --approach`, which reads it
  line by line, so write it as a plain `approach: low-code` line under the scenario's `id`.

Inside a phase:

- `lead` is a persona id from `catalog.yml` (linked on the page) or a business role such as `Compliance analyst`.
- `stage` is the [app lifecycle]({{ '/sdlc/' | relative_url }}) stage the phase sits in, such as `design` or `release`.
  It is required when the lead is a persona, and left out for business-role phases that use the app rather than
  build it.
- Each step names a skill as `<plugin>:<skill>`, an example `prompt` and the `output` it produces.
- `gate` is the evidence that has to exist before the next phase starts.

Add the scenario to one `program` stage, then run `make validate`. Validation fails if a skill, persona, MCP plugin
or related scenario doesn't exist, or if two of the scenario's skills share a folder name and so can't be installed
together, so a renamed upstream skill is caught in the weekly sync pull request rather than
on the live site. Keep outcomes as measures to track, not claimed results, and use made-up organisations.

## Map skills to the lifecycle

The [App lifecycle]({{ '/sdlc/' | relative_url }}) page is generated from
[`sdlc.yml`](https://github.com/{{ site.data.catalog.repository | default: "akashtalole/Sky-Skills-Marketplace" }}/blob/main/sdlc.yml).
It defines the tracks (kinds of app) and the stages. Each stage has a question, a summary, the personas that lead
it, what it produces, an exit checklist, a gate, its MCP plugins and, for each track, the skills that carry it:

```yaml
    tracks:
      pro-code:
        - skill: azure:azure-deploy
          use: Deploy a prepared application with the Azure Developer CLI.
```

Keep that layout: `install-skills.sh --stage` and `--track` read the file line by line, and validation fails if the
YAML and the line-by-line reading disagree. Validation also fails if a skill doesn't exist, a skill is listed twice
in one track, or two mapped skills share a folder name (skill folders are flat when copied).

## Upstream (vendored) plugins

Plugins with a `.upstream.json` file are copied from official and community repositories by
`scripts/sync_upstream.py`. Don't edit them here: change [`upstream/sources.yaml`](https://github.com/{{ site.data.catalog.repository | default: "akashtalole/Sky-Skills-Marketplace" }}/blob/main/upstream/sources.yaml)
and run `make sync ONLY=<source-id>`. A weekly workflow proposes upstream updates as a pull request. See
[Sources and licences]({{ '/sources/' | relative_url }}).
