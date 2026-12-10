# Sky Skills Marketplace

**Enterprise Agent Skills and MCP servers for Claude Code and GitHub Copilot: persona kits for DevOps, security,
developers, low-code makers and architects, on greenfield and brownfield projects.**

[![Validate marketplace](https://github.com/akashtalole/Sky-Skills-Marketplace/actions/workflows/validate.yml/badge.svg)](https://github.com/akashtalole/Sky-Skills-Marketplace/actions/workflows/validate.yml)
[![Deploy catalog](https://github.com/akashtalole/Sky-Skills-Marketplace/actions/workflows/pages.yml/badge.svg)](https://github.com/akashtalole/Sky-Skills-Marketplace/actions/workflows/pages.yml)

📚 **Browse the catalog:** https://akashtalole.github.io/Sky-Skills-Marketplace/

This repository is a single [plugin marketplace](https://code.claude.com/docs/en/plugin-marketplaces) that both
**Claude Code** and the **GitHub Copilot CLI** read. It combines:

- **First-party plugins** written here: Terraform platform engineering on Azure, Azure DevOps (projects, repos,
  pipelines and boards as code), security engineering, pro-code and low-code delivery, delivery playbooks, and four
  pre-configured **MCP servers** (Azure, Azure DevOps, Terraform, GitHub).
- **Vendored plugins** from the official Microsoft, HashiCorp, .NET and community skill repositories, each pinned to
  a commit with its licence and a `.upstream.json` provenance file, and refreshed by a reviewed weekly pull request.

Every skill uses the open [Agent Skills](https://agentskills.io) format (`SKILL.md` folders), so it works in either
agent, in VS Code and in the Copilot coding agent. A [Just the Docs](https://just-the-docs.com) site on GitHub Pages
is generated from the same files.

## Quick start

**Claude Code**

```bash
claude plugin marketplace add akashtalole/Sky-Skills-Marketplace
claude plugin install terraform-platform@sky-skills
```

**GitHub Copilot CLI**

```bash
copilot plugin marketplace add akashtalole/Sky-Skills-Marketplace
copilot plugin install terraform-platform@sky-skills
```

**VS Code, Copilot coding agent, or any agent that reads skill folders**

```bash
git clone https://github.com/akashtalole/Sky-Skills-Marketplace.git
cd Sky-Skills-Marketplace
./scripts/install-skills.sh --target copilot --persona devops            # one persona kit
./scripts/install-skills.sh --target claude --scenario azure-landing-zone # one scenario's skills
./scripts/install-skills.sh --target claude --approach low-code            # every low-code scenario's skills
./scripts/install-skills.sh --target copilot --stage test --track low-code  # one lifecycle stage of one app track
./scripts/install-skills.sh --target repo --dest ../svc --tier first-party  # ../svc/.github/skills
```

To pre-register the marketplace, roll out persona kits and block unreviewed tiers for everyone, see
[Enterprise rollout](https://akashtalole.github.io/Sky-Skills-Marketplace/enterprise/).

## Persona kits

Each kit lists the plugins and MCP servers to install, a managed-settings snippet, and step-by-step greenfield and
brownfield journeys. See [Personas](https://akashtalole.github.io/Sky-Skills-Marketplace/personas/).

| Persona | Start with |
|---|---|
| DevOps & platform engineer | `terraform-platform`, `azure-devops-platform`, `mcp-azure-devops`, `mcp-terraform` |
| Security engineer | `security-engineering`, `engineering-standards`, `azure-advisor` |
| Pro-code developer | `pro-code-delivery`, `engineering-standards`, `github-copilot-modernization`, `agent365` |
| Low-code maker & fusion team | `low-code-fusion`, the Power Platform plugins, `powercat-*`, `copilot-studio` |
| Architect | `delivery-playbooks`, `architecture-docs`, `terraform-platform` |
| Data & analytics | `fabric-skills`, `powerbi-authoring`, `azure-kusto-graph-skills` |

## End-to-end scenarios

[Scenarios](https://akashtalole.github.io/Sky-Skills-Marketplace/scenarios/) walk through real-world enterprise
programmes phase by phase: who leads, the skill for each step, an example prompt, what you get back, and the gate
before the next phase. They are defined in [`scenarios.yml`](scenarios.yml), and validation fails if any step
points at a skill that doesn't exist.

Each scenario is tagged with how it is built: 🧩 **low-code** (makers with Power Platform, Copilot Studio or
ready-made skills), 💻 **pro-code** (developers writing code and infrastructure) or 🤝 **fusion** (both on one
solution). Filter by approach on the scenarios page, or install every skill of one approach with
`install-skills.sh --approach low-code`.

| Stage | Scenarios |
|---|---|
| Foundation | 💻 Azure landing zone and platform pipeline · 💻 Bring a click-ops estate under Terraform · 💻 Azure DevOps to GitHub Enterprise · 🧩 Govern citizen development across the tenant · 🧩 Get SharePoint ready for Microsoft 365 Copilot |
| Secure delivery | 💻 Secure SDLC for a regulated team · 💻 New customer API from idea to production |
| Modernise | 💻 Legacy .NET onto Azure · 💻 Java Struts to Spring Boot on Azure · 💻 Oracle to Azure Database for PostgreSQL · 🧩 Retire InfoPath, Access and Nintex forms · 💻 Business Central quality gate · 🧩 Airtable to Dataverse and Power Apps · 🤝 BizTalk to Logic Apps · 💻 AWS Lambda to Azure Functions |
| Build with low-code | 🤝 Fusion-team inspection app · 🧩 Citizen permit portal on Power Pages · 🧩 Supplier onboarding model-driven app · 🧩 Invoice bottleneck with process mining · 🧩 Copilot Studio help-desk agent · 🧩 Customer service agent for orders and returns · 🤝 Time and expense code app · 🤝 Offline mobile app for field crews · 🧩 Bid response workspace on SharePoint · 🤝 SAP data in Copilot Studio through MCP · 🤝 Native scanning control for Power Apps · 🤝 React member portal on Power Pages |
| Build with pro-code, data and AI | 💻 Microsoft Fabric analytics · 💻 Agent 365 AI teammate · 💻 Grounded assistant on Foundry and AI Search · 💻 Event-driven orders with Functions and Service Bus · 💻 Declarative agent with an API plugin for Microsoft 365 Copilot · 💻 Real-time cold chain on Fabric · 💻 Dynamics 365 Finance and Operations extension |
| Run and optimise | 💻 Incident to blameless postmortem · 💻 Cut Azure spend without cutting reliability · 🧩 Healthy self-service Power BI · 🧩 Desktop automation under control |
| Industry outcomes | 🧩 Regulatory change, policy gaps and KYC in a bank · 🧩 Prior authorisation and denial appeals · 🧩 Plant maintenance, quality and supply |

## App lifecycle

The [App lifecycle](https://akashtalole.github.io/Sky-Skills-Marketplace/sdlc/) page maps the skills onto the eight
stages every enterprise app goes through (plan, design, build, test, secure and govern, release, operate and
optimise) for five tracks: pro-code apps, low-code apps, AI agents, data and analytics, and platform and
infrastructure. It is interactive:

- **Lifecycle wheel and track switcher.** Select a stage to see its skills, who leads it, what it produces, the MCP
  servers it uses, and the scenario phases that sit in it, with example prompts.
- **Exit checklists.** Tick off each stage's exit criteria; progress is kept in your browser.
- **Heatmaps.** See where each scenario spends its effort and which persona leads each stage.
- **Kit builder.** Add skills as you explore and get ready-to-copy install commands for Claude Code, the Copilot CLI
  or `install-skills.sh`, plus a link to share the kit.

The map lives in [`sdlc.yml`](sdlc.yml), and each scenario phase names its stage. Validation checks every reference,
and `install-skills.sh --stage <id> --track <id>` installs straight from the same map.
| Industry outcomes | Bank regulatory change and KYC · Prior authorisation and denial appeals · Plant maintenance, quality and supply |

## First-party plugins

| Plugin | Skills |
|---|---|
| [`terraform-platform`](plugins/terraform-platform) | `terraform-azure-standards`, `terraform-ado-pipeline`, `terraform-github-pipeline`, `terraform-brownfield-import`, `azure-landing-zone` |
| [`azure-devops-platform`](plugins/azure-devops-platform) | `ado-project-as-code`, `ado-pipeline-templates`, `ado-boards-planning`, `ado-repo-governance`, `ado-to-github-migration` |
| [`security-engineering`](plugins/security-engineering) | `threat-model-stride`, `iac-security-review`, `pipeline-supply-chain`, `azure-identity-review`, `security-findings-triage` |
| [`pro-code-delivery`](plugins/pro-code-delivery) | `greenfield-service-blueprint`, `brownfield-codebase-assessment`, `modernization-roadmap` |
| [`low-code-fusion`](plugins/low-code-fusion) | `power-platform-alm`, `power-platform-governance`, `copilot-studio-enterprise`, `fusion-team-delivery` |
| [`delivery-playbooks`](plugins/delivery-playbooks) | `greenfield-kickoff`, `brownfield-onboarding`, `well-architected-review` |
| [`engineering-standards`](plugins/engineering-standards) | `code-review`, `commit-messages`, `secure-coding` |
| [`devops-toolkit`](plugins/devops-toolkit) | `incident-postmortem`, `release-notes` |
| [`architecture-docs`](plugins/architecture-docs) | `adr`, `api-design-review` |
| [`mcp-azure-devops`](plugins/mcp-azure-devops) | Azure DevOps MCP Server (Boards, Repos, Pipelines, Wiki, Test Plans, Advanced Security) + `ado-mcp-workflows` |
| [`mcp-terraform`](plugins/mcp-terraform) | HashiCorp Terraform MCP Server (registry docs) + `terraform-mcp-research` |
| [`mcp-github`](plugins/mcp-github) | GitHub remote MCP Server + `github-mcp-workflows` |
| [`mcp-azure`](plugins/mcp-azure) | Azure MCP Server, read-only + `azure-mcp-operations` |

## Upstream sources

Vendored with `scripts/sync_upstream.py` from [`upstream/sources.yaml`](upstream/sources.yaml); hooks are removed and
every plugin records its source commit. Trust tiers: **vendor-official** (published by the product vendor) and
**community** (review before enabling organisation-wide).

| Publisher | Repositories |
|---|---|
| Microsoft | `azure-skills`, `skills`, `azure-dev-tools`, `azure-devops-skills`, `power-platform-skills`, `Dataverse-skills`, `skills-for-copilot-studio`, `copilot-studio-plugin`, `skills-for-fabric`, `postgres-skills`, `typescript-skills`, `github-copilot-modernization`, `BCQuality`, `agent365-skills`, `power-cat-skills`, `cat-agent-skills`, `microsoftgraph/dev-skills`, `microsoftdocs/mcp` |
| HashiCorp | `hashicorp/agent-skills` (Terraform, Packer) |
| .NET Foundation | `dotnet/skills` |
| Community | `github/awesome-copilot`, `pnp/sharepoint-skills`, community submissions in `microsoft/cat-agent-skills` |

The [Sources and licences](https://akashtalole.github.io/Sky-Skills-Marketplace/sources/) page lists every pinned
commit, licence, and the sources reviewed but not vendored.

## Repository layout

```text
.claude-plugin/marketplace.json     # marketplace manifest (Claude Code + Copilot CLI)
catalog.yml                         # categories and persona kits (plugins, MCP, greenfield/brownfield steps)
scenarios.yml                       # end-to-end scenarios: phases, steps (skill, prompt, output) and gates
sdlc.yml                            # app lifecycle: stages x tracks of skills, checklists and gates
plugins/<plugin>/
  .claude-plugin/plugin.json        # name, version, owner, license
  .mcp.json                         # MCP servers, for plugins that start one
  .upstream.json                    # provenance, for vendored plugins only
  skills/<skill>/SKILL.md           # one folder per skill, plus templates and references
upstream/sources.yaml               # upstream repositories, pinned commits, tiers and licences
templates/skill/SKILL.md            # starting point for new skills
scripts/catalog.py                  # validate, scaffold, check versions, generate site pages
scripts/sync_upstream.py            # vendor and bump upstream plugins
scripts/install-skills.sh           # copy skills into ~/.copilot/skills, .github/skills, ...
docs/                               # Just the Docs site (catalog, persona, scenario and lifecycle data generated at build time)
.github/workflows/                  # validation on every PR, weekly upstream sync PR, Pages deployment
```

## Add a skill

```bash
pip install -r scripts/requirements.txt
python3 scripts/catalog.py new-skill engineering-standards my-skill --description "What it does. Use when ..."
# edit plugins/engineering-standards/skills/my-skill/SKILL.md, bump the plugin version
make validate
```

Never edit vendored plugins (those with `.upstream.json`): change `upstream/sources.yaml` and run `make sync`. See
[CONTRIBUTING.md](CONTRIBUTING.md) for the full workflow and authoring guidelines.

## Develop the site locally

Requires Ruby 3.1+ with Bundler, and Python 3.9+.

```bash
make serve    # generates catalog pages, then serves http://127.0.0.1:4000/Sky-Skills-Marketplace/
```

| Command | Does |
|---|---|
| `make validate` | Policy checks (`scripts/catalog.py validate --strict`) plus `claude plugin validate` on the marketplace and first-party plugins if the CLI is installed |
| `make check-versions` | Fails if a plugin changed since `origin/main` without a version bump |
| `make sync` / `make bump` | Re-vendor upstream plugins at the pinned commits / move the pins to upstream heads (`ONLY=<source-id>` for one) |
| `make site` | Generates the catalog and builds the site into `docs/_site` |
| `make clean` | Removes generated and build files |

## Publishing the site

1. In **Settings → Pages**, set **Source** to **GitHub Actions**.
2. Push to `main`. The [Deploy catalog](.github/workflows/pages.yml) workflow regenerates the catalog from
   `plugins/` and `catalog.yml` and publishes it.

If you fork or rename this repository, update `url`, `baseurl` and the GitHub links in
[`docs/_config.yml`](docs/_config.yml).

## License

Marketplace tooling and first-party plugins are licensed under [Apache 2.0](LICENSE). Vendored plugins keep their
upstream licence (MIT, CC-BY-4.0 and MIT, or MPL-2.0), which is copied into each plugin folder and declared in its
`plugin.json`.
