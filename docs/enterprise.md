---
title: Enterprise rollout
layout: default
nav_order: 9
permalink: /enterprise/
description: "Roll out the Sky Skills marketplace to every developer with managed settings, version pinning and governance."
---

{%- assign repo = site.data.catalog.repository | default: "akashtalole/Sky-Skills-Marketplace" -%}
{%- assign market = site.data.catalog.marketplace.name | default: "sky-skills" -%}

# Enterprise rollout
{: .no_toc }

How administrators register this marketplace for everyone, require or block
plugins, control updates, and keep the catalog trustworthy.
{: .fs-6 .fw-300 }

<details open markdown="block">
  <summary>On this page</summary>
  {: .text-delta }
1. TOC
{:toc}
</details>

## Claude Code

Claude Code reads **managed settings** that users can't override. Deliver them as
server-managed settings from the Claude admin console, through MDM, or as a
`managed-settings.json` file. See
[Claude Code settings](https://code.claude.com/docs/en/settings) for file locations.

### Register the marketplace and require plugins

```json
{
  "extraKnownMarketplaces": {
    "{{ market }}": {
      "source": { "source": "github", "repo": "{{ repo }}" },
      "autoUpdate": true
    }
  },
  "enabledPlugins": {
    "engineering-standards@{{ market }}": true
  }
}
```

- `autoUpdate: true` keeps everyone on the latest released version. It's off by
  default for third-party marketplaces.
- In `enabledPlugins`, `true` force-enables a plugin and `false` blocks it at every
  scope and hides it.

### Allow only approved marketplaces

`strictKnownMarketplaces` is an allow-list of marketplace sources. It doesn't
register anything by itself, so pair it with `extraKnownMarketplaces`:

```json
{
  "strictKnownMarketplaces": [
    { "source": "github", "repo": "{{ repo }}" },
    { "source": "github", "repo": "anthropics/claude-plugins-official" }
  ],
  "extraKnownMarketplaces": {
    "{{ market }}": {
      "source": { "source": "github", "repo": "{{ repo }}" },
      "autoUpdate": true
    }
  }
}
```

{: .warning }
An empty `strictKnownMarketplaces` list (`[]`) blocks **every** marketplace,
including the official one. To block specific sources instead, use
`blockedMarketplaces`.

Full reference: [Manage plugins for your organization](https://code.claude.com/docs/en/plugins/org).

### Roll out persona kits

Each [persona page]({{ '/personas/' | relative_url }}) ends with a ready-made `enabledPlugins` block for that role.
Deliver it to the matching group through server-managed settings or MDM: platform engineers get the DevOps kit,
security engineers the Security kit, and so on. Kits overlap, so a person in two groups gets each plugin once.

### Gate by trust tier

Every plugin has a [trust tier]({{ '/sources/' | relative_url }}). A sensible default is to force-enable a few
first-party plugins, leave vendor-official plugins available to install, and block community plugins until a team
asks for one and it has been reviewed:

{% assign catalog = site.data.catalog %}{% assign community = catalog.plugins | where: "tier", "community" %}
```json
{
  "enabledPlugins": {
    "engineering-standards@{{ market }}": true,
    "security-engineering@{{ market }}": true{% for p in community %},
    "{{ p.name }}@{{ market }}": false{% endfor %}
  }
}
```

Unblock a community plugin by deleting its line once its owning team has reviewed it.

### Govern MCP servers

MCP servers run code or call services with the user's identity. Start them read-only, scope tokens, and allowlist
the exact servers you approve with `allowedMcpServers`. See [MCP servers]({{ '/mcp/' | relative_url }}#governance)
for a ready-made allowlist.

## GitHub Copilot

Copilot reads the same keys from an enterprise `managed-settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "{{ market }}": {
      "source": { "source": "github", "repo": "{{ repo }}" },
      "autoUpdate": true
    }
  },
  "enabledPlugins": {
    "engineering-standards@{{ market }}": true
  }
}
```

- The key under `extraKnownMarketplaces` **must** match the `name` in
  `marketplace.json`, which is `{{ market }}`.
- `strictKnownMarketplaces` restricts users to the sources you list and turns off
  the built-in marketplaces.
- Team maintainers can also add marketplaces and choose default plugins for their
  team in the organization's Copilot settings.
- For one repository, set defaults in `.github/copilot/settings.json` using
  `enabledPlugins`.

Full reference: [Manage plugin marketplaces and plugins](https://docs.github.com/en/copilot/how-tos/administer-copilot/manage-for-enterprise/use-managed-settings/manage-plugin-marketplaces-and-plugins).

For the Copilot **coding agent**, which reads skills from the repository, commit
skills to `.github/skills/` with
[`install-skills.sh`]({{ '/install/github-copilot/' | relative_url }}#copilot-coding-agent).

## Releases and versioning

| Rule | Why |
|:--|:--|
| Every plugin has a semantic `version` in its `plugin.json` | Claude Code and Copilot deliver an update only when the version changes |
| CI fails a pull request that changes a plugin without bumping its version | Otherwise merged fixes silently never reach users |
| `version` lives only in `plugin.json`, never in `marketplace.json` | If both are set, `plugin.json` wins and the two drift |
| Breaking changes to a skill's behaviour or output format bump the **major** version | Teams that pin can plan the upgrade |
| Tag marketplace releases `vMAJOR.MINOR.PATCH` | Regulated teams can pin `{{ repo }}#v1.2.0` |

## Governance

Skills are prompts that run with a developer's permissions, so treat them like code.

1. **Ownership.** Every plugin names an owning team in `plugin.json`, and
   `.github/CODEOWNERS` routes each plugin's reviews to that team.
2. **Branch protection.** Protect `main`: require pull requests, require a CODEOWNERS
   review, and require the **Validate marketplace** check to pass.
3. **Automated checks.** On every pull request, CI runs:
   - `claude plugin validate`: the official manifest validator, on the marketplace and every first-party plugin
   - `scripts/catalog.py validate --strict`: naming, frontmatter, size limits,
     duplicate skill names, broken links and catalog metadata
   - `scripts/catalog.py check-versions`: changed plugins must bump their version
4. **Security review.** Reviewers check that skills:
   - contain no secrets, customer data or internal hostnames
   - don't tell the agent to fetch and follow instructions from untrusted URLs
   - don't pre-approve broad tools such as unrestricted shell access
   - add no hooks, MCP servers or executables without a security sign-off. These
     run code on developers' machines.
5. **Vendored updates.** Upstream plugins change only through the scheduled sync pull request, reviewed like any
   other change. Read the diff for new MCP servers, hooks, scripts and licence changes before merging.
6. **Lifecycle.** Deprecate a skill by saying so at the top of its description and
   naming its replacement. Remove it in the next major version.

## Hosting the catalog site

The catalog site is built by GitHub Actions and published to GitHub Pages.

- **Public repository**: the site is public at `https://<owner>.github.io/<repo>/`.
- **Private or internal repository** on GitHub Enterprise Cloud: set Pages
  visibility to **Private** so only people with read access to the repository can
  see the site.
