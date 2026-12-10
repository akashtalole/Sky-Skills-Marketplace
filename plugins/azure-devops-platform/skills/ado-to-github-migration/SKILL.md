---
name: ado-to-github-migration
description: Plan and execute a migration from Azure DevOps to GitHub Enterprise Cloud - inventory, wave planning, repository migration with GitHub Enterprise Importer or Enterprise Live Migrations, pipeline conversion with GitHub Actions Importer or rewiring Azure Pipelines to GitHub repositories, Azure Boards links through the Azure Boards app, identity (mannequin) reclaim, governance re-creation with rulesets, and Azure DevOps retirement. Use for whole-organization moves, single-team pilots, or hybrid setups that keep Boards and Pipelines in Azure DevOps.
license: Apache-2.0
metadata:
  owner: Platform Engineering
  version: "1.0"
---

# Azure DevOps to GitHub migration

Migrations fail on governance, identity and pipelines far more often than on Git itself. Plan
those first. Decide the **target operating model** before moving anything:

| Model | Repos | CI/CD | Work tracking | When |
|:--|:--|:--|:--|:--|
| Full move | GitHub | GitHub Actions | GitHub Issues/Projects | New operating model, teams ready to change tools |
| Hybrid (most common first step) | GitHub | Azure Pipelines rewired to GitHub repos | Azure Boards via the Azure Boards app (`AB#123`) | Keep delivery stable; move code and security tooling first |
| Code only | GitHub | Azure Pipelines | Azure Boards | Short-term, e.g. to adopt Copilot and Advanced Security quickly |

## 1. Inventory and plan waves

- Inventory per project: repositories (size, LFS, last commit), pipelines (YAML vs classic,
  service connections, agent pools), Boards usage, wikis, artifacts feeds, service hooks,
  extensions. GitHub Enterprise Importer's ADO extension can produce an inventory report;
  the Azure DevOps MCP server can fill in the details.
- Classify repositories: migrate, archive (read-only, no migration), or delete. Track every
  repository in a wave plan such as [templates/wave-plan.csv](templates/wave-plan.csv).
- Waves of 10–50 repositories by team, pilot first with a willing team and a non-critical app.
- Freeze window per wave: when the Azure DevOps repository becomes read-only.

## 2. Prepare GitHub first

- Enterprise, organizations and teams mapped from Azure DevOps projects and groups; identity
  through SAML/OIDC SSO (Enterprise Managed Users if that is the model) and SCIM group sync.
- **Rulesets** at organization level reproducing the Azure Repos baseline (`ado-repo-governance`):
  required reviews, status checks, linear history, no force-push, plus secret scanning push
  protection, dependency review and code scanning.
- Actions policy: allowed actions list, required reusable workflows for deployments
  (`terraform-platform:terraform-github-pipeline`), OIDC to Azure with federated credentials per
  repository environment. No cloud secrets in GitHub secrets.

## 3. Migrate repositories

Two supported tools; confirm the current commands with their `--help` before scripting:

- **GitHub Enterprise Importer** (GitHub CLI extension for Azure DevOps sources, `gh ado2gh`):
  migrates Git history, pull requests with comments, work item links on PRs, and branch policies
  as the source state. Generate a per-wave script, review it, run it. Authenticate to Azure
  DevOps with an Entra token or a short-lived PAT, and to GitHub with a token scoped to the
  target organization. Revoke both after the wave.
- **Enterprise Live Migrations** (Azure DevOps, `az devops migrations create`, preview): keeps
  the Azure DevOps repository writable while it syncs, optionally rewires pipelines and creates the
  Boards connection, then cuts over (within 21 days of starting the sync).

After each repository: compare branches, tags and commit counts; check open PRs; set visibility
(private or internal); apply team access.

## 4. Pipelines

- **Hybrid:** rewire Azure Pipelines to the GitHub repository (GitHub service connection with the
  Azure Pipelines GitHub app). Branch protection moves to rulesets with the pipeline as a required
  status check.
- **Full move:** use **GitHub Actions Importer** (`gh actions-importer`) to audit, forecast,
  dry-run and migrate Azure Pipelines definitions. Treat its output as a draft: replace
  service-connection logins with `azure/login` using OIDC, environments with GitHub environments
  plus required reviewers, and variable groups with environment variables and Key Vault.
- Classic release pipelines do not convert cleanly: rebuild them on the reusable workflows.

## 5. Boards and identities

- Install the **Azure Boards app** on the GitHub organization and connect the repositories;
  `AB#<id>` in commits and PRs links work items. Update PR templates to ask for it.
- Reclaim **mannequins** (placeholder identities for migrated history) to real GitHub users after
  each wave, so history and PR authorship are attributed correctly.

## 6. Cut over and retire

- Per wave: freeze → final sync → verify → switch pipelines → make Azure DevOps repo read-only
  (disable, do not delete) → announce.
- Keep Azure DevOps read-only for an agreed retention period for audit; export what compliance
  requires; then remove licenses and service connections.

## Review checklist

- [ ] Target operating model chosen and written down
- [ ] Rulesets, push protection and Actions policies in GitHub before the first wave
- [ ] Wave plan with owners, freeze windows and rollback (Azure DevOps stays intact until verified)
- [ ] Tokens used for migration are short-lived and revoked after each wave
- [ ] Pipelines either rewired or converted, with OIDC to Azure and no stored cloud secrets
- [ ] Boards connected, mannequins reclaimed, old repositories read-only
