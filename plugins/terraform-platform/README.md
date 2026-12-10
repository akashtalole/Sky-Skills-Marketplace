# Terraform Platform

Skills that make Claude Code and GitHub Copilot write, ship and adopt Terraform on Azure the way the
platform team runs it:

| Skill | Use it to |
|:--|:--|
| `terraform-azure-standards` | Lay out a repository, pin versions, configure the azurerm backend with Entra ID, name and tag resources, prefer Azure Verified Modules |
| `terraform-ado-pipeline` | Build a plan → approve → apply pipeline in Azure Pipelines with workload identity federation and drift detection |
| `terraform-github-pipeline` | Build the same flow in GitHub Actions with OIDC, PR plan comments and protected environments |
| `terraform-brownfield-import` | Bring existing Azure resources under Terraform with `import` blocks and a zero-diff gate |
| `azure-landing-zone` | Stand up Azure landing zones and subscription vending with Azure Verified Modules |

Pair it with the `mcp-terraform` plugin (Terraform Registry and HCP Terraform) and `mcp-azure`
(read-only Azure inventory), and with the vendored HashiCorp `terraform` plugin for provider and
module authoring.

Every skill ships templates you can copy. No secrets are stored anywhere: pipelines authenticate
with workload identity federation and state is read with Microsoft Entra ID.

## Install

```bash
/plugin install terraform-platform@sky-skills          # Claude Code (after: /plugin marketplace add akashtalole/Sky-Skills-Marketplace)
copilot plugin install terraform-platform@sky-skills   # GitHub Copilot CLI
```

