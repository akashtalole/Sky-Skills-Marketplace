# Azure DevOps Platform

Skills for running Azure DevOps (Repos, Pipelines, Boards) as a governed, self-service platform
instead of a collection of hand-configured projects:

| Skill | Use it to |
|:--|:--|
| `ado-project-as-code` | Manage projects, repositories, branch policies, environments with checks, workload identity service connections, variable groups and teams with the `azuredevops` Terraform provider |
| `ado-pipeline-templates` | Build the central templates repository: an `extends` template with mandatory stages, and the required-template check that enforces it |
| `ado-boards-planning` | Turn a goal or PRD into epics, features and user stories with acceptance criteria, create iterations, and plan a sprint through the Azure DevOps MCP server |
| `ado-repo-governance` | Set and audit branch policies, merge strategy, secret and credential checks, and GitHub Advanced Security for Azure DevOps across many repositories |
| `ado-to-github-migration` | Plan and run a migration of repositories, pipelines and boards links from Azure DevOps to GitHub |

Install the `mcp-azure-devops` plugin for the Azure DevOps MCP server, and the vendored
Microsoft `azure-devops` plugin for ready-made read skills (backlog summaries, build summaries,
security alert review). Skills that write to Azure DevOps always show the planned changes and ask
for confirmation first.

## Install

```bash
/plugin install azure-devops-platform@sky-skills          # Claude Code (after: /plugin marketplace add akashtalole/Sky-Skills-Marketplace)
copilot plugin install azure-devops-platform@sky-skills   # GitHub Copilot CLI
```

