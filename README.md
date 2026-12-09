# Sky Skills Marketplace

**The enterprise catalog of Agent Skills for Claude Code and GitHub Copilot.**

[![Validate marketplace](https://github.com/akashtalole/Sky-Skills-Marketplace/actions/workflows/validate.yml/badge.svg)](https://github.com/akashtalole/Sky-Skills-Marketplace/actions/workflows/validate.yml)
[![Deploy catalog](https://github.com/akashtalole/Sky-Skills-Marketplace/actions/workflows/pages.yml/badge.svg)](https://github.com/akashtalole/Sky-Skills-Marketplace/actions/workflows/pages.yml)

📚 **Browse the catalog:** https://akashtalole.github.io/Sky-Skills-Marketplace/

This repository is a single [plugin marketplace](https://code.claude.com/docs/en/plugin-marketplaces)
that both **Claude Code** and the **GitHub Copilot CLI** read. Each plugin bundles
[Agent Skills](https://agentskills.io) (`SKILL.md` folders), so the same skill works in either agent,
in VS Code, and in the Copilot coding agent. A [Just the Docs](https://just-the-docs.com) site on
GitHub Pages is generated from the same files.

## Quick start

**Claude Code**

```text
/plugin marketplace add akashtalole/Sky-Skills-Marketplace
/plugin install engineering-standards@sky-skills
```

**GitHub Copilot CLI**

```bash
copilot plugin marketplace add akashtalole/Sky-Skills-Marketplace
copilot plugin install engineering-standards@sky-skills
```

**VS Code, Copilot coding agent, or any agent that reads skill folders**

```bash
git clone https://github.com/akashtalole/Sky-Skills-Marketplace.git
cd Sky-Skills-Marketplace
./scripts/install-skills.sh --target copilot                         # ~/.copilot/skills
./scripts/install-skills.sh --target repo --dest ../my-service       # ../my-service/.github/skills
```

To pre-register the marketplace and require plugins for everyone, see
[Enterprise rollout](https://akashtalole.github.io/Sky-Skills-Marketplace/enterprise/).

## What's in the catalog

| Plugin | Category | Skills |
|---|---|---|
| [`engineering-standards`](plugins/engineering-standards) | Engineering | `code-review`, `commit-messages`, `secure-coding` |
| [`devops-toolkit`](plugins/devops-toolkit) | DevOps | `incident-postmortem`, `release-notes` |
| [`architecture-docs`](plugins/architecture-docs) | Architecture | `adr`, `api-design-review` |

## Repository layout

```text
.claude-plugin/marketplace.json     # marketplace manifest (Claude Code + Copilot CLI)
plugins/<plugin>/
  .claude-plugin/plugin.json        # name, version, owner, license
  skills/<skill>/SKILL.md           # one folder per skill, plus optional supporting files
templates/skill/SKILL.md            # starting point for new skills
scripts/catalog.py                  # validate, scaffold, check versions, generate site pages
scripts/install-skills.sh           # copy skills into ~/.copilot/skills, .github/skills, ...
docs/                               # Just the Docs site (catalog pages generated at build time)
.github/workflows/                  # validation on every PR, Pages deployment on main
```

## Add a skill

```bash
pip install -r scripts/requirements.txt
python3 scripts/catalog.py new-skill engineering-standards my-skill --description "What it does. Use when ..."
# edit plugins/engineering-standards/skills/my-skill/SKILL.md, bump the plugin version
make validate
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full workflow and authoring guidelines.

## Develop the site locally

Requires Ruby 3.1+ with Bundler, and Python 3.9+.

```bash
make serve    # generates catalog pages, then serves http://127.0.0.1:4000/Sky-Skills-Marketplace/
```

| Command | Does |
|---|---|
| `make validate` | Policy checks (`scripts/catalog.py validate --strict`) plus `claude plugin validate .` if the CLI is installed |
| `make check-versions` | Fails if a plugin changed since `origin/main` without a version bump |
| `make site` | Generates the catalog and builds the site into `docs/_site` |
| `make clean` | Removes generated and build files |

## Publishing the site

1. In **Settings → Pages**, set **Source** to **GitHub Actions**.
2. Push to `main`. The [Deploy catalog](.github/workflows/pages.yml) workflow regenerates the catalog
   from `plugins/` and publishes it.

If you fork or rename this repository, update `url`, `baseurl` and the GitHub links in
[`docs/_config.yml`](docs/_config.yml).

## License

Marketplace tooling is licensed under [Apache 2.0](LICENSE). Each plugin declares its own license
in its `plugin.json`.
