# Security Engineering

Skills that put the security team's judgement into every engineer's assistant, for new builds
and for estates that already run:

| Skill | Use it to |
|:--|:--|
| `threat-model-stride` | Model a system or change with data flows, trust boundaries and STRIDE, and turn threats into backlog items |
| `iac-security-review` | Review Terraform and Bicep for Azure misconfigurations, with exact provider arguments and scanner mapping |
| `pipeline-supply-chain` | Harden GitHub Actions and Azure Pipelines: identities, pinning, permissions, provenance and SBOMs |
| `azure-identity-review` | Review Azure RBAC, Entra ID applications, managed identities and federated credentials for excess privilege and secrets |
| `security-findings-triage` | Deduplicate and rank findings from Defender for Cloud, Advanced Security and scanners, and assign owners and SLAs |

Combine with `engineering-standards:secure-coding` for code-level guidance, the vendored
`azure:azure-compliance` skill for Azure compliance checks, and the `azure-devops:security-alert-review`
skill for Advanced Security alerts in Azure DevOps.

## Install

```bash
/plugin install security-engineering@sky-skills          # Claude Code (after: /plugin marketplace add akashtalole/Sky-Skills-Marketplace)
copilot plugin install security-engineering@sky-skills   # GitHub Copilot CLI
```

