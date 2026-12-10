---
name: iac-security-review
description: Security review of Terraform (azurerm, azapi) and Bicep code for Azure - public exposure, network isolation, identity and keys, encryption, logging, and privileged role assignments - with exact provider arguments, severity, and the scanner rule that catches it (Checkov, tflint, Microsoft Defender for Cloud IaC scanning). Use when reviewing a pull request or plan, auditing an existing IaC repository, or defining policy-as-code guardrails.
license: Apache-2.0
metadata:
  owner: Security Engineering
  version: "1.0"
---

# Infrastructure-as-code security review (Azure)

Review the code **and** the plan. Code shows intent; the plan shows what will actually change,
including defaults the code does not state.

## How to review

1. **Find the blast radius first:** role assignments, network rules, public endpoints, identities,
   key and secret handling, and anything being destroyed or replaced (`terraform show -json tfplan`).
2. **Check each resource against [reference/azure-controls.md](reference/azure-controls.md).**
   It lists the azurerm arguments (provider 5.x names) and the secure value. When a resource is
   created by an Azure Verified Module, check the module inputs, not just raw resources.
3. **Defaults matter.** A missing argument means the provider or Azure default, which is often the
   insecure one (for example, storage `public_network_access` defaults to `Enabled`).
4. **Run the scanners** the pipeline runs (`checkov -d . --framework terraform`, `tflint` with the
   azurerm ruleset) and reconcile: a scanner finding that is a false positive needs an inline
   skip with a reason (`#checkov:skip=CKV_AZURE_xx:reason`), never a global skip.
5. **Guardrails, not just review.** For every high finding, say which **Azure Policy** (deny or
   modify) at the landing zone would prevent it everywhere. The ALZ policy set covers many.

## Severity

| Severity | Meaning | Examples |
|:--|:--|:--|
| Critical | Direct compromise or data exposure | Owner/UAA to a workload identity at subscription scope; storage or database open to the internet with key auth; secrets in code or state outputs |
| High | Exposure that needs one more mistake | Public network access enabled without firewall rules; key auth enabled where Entra auth is available; Key Vault without purge protection in production |
| Medium | Weakens detection or defence in depth | No diagnostic settings; TLS below 1.2; no resource locks on stateful production resources |
| Low | Hygiene | Missing tags; naming; unpinned module versions in non-prod |

## Report format

For each finding: severity, file and line, resource address, what is wrong, the exact fix (the
argument and value), and the policy or scanner rule that would catch it next time. End with a
verdict: **block**, **approve with follow-ups** (create the follow-up work items), or **approve**.

## Secrets and state

- No secret values in `.tf`, `.tfvars`, Bicep parameters or pipeline variables. Use Key Vault
  references, `ephemeral` resources and write-only arguments (Terraform 1.11+) where the provider
  supports them, or have the resource generate and store its own secret.
- Treat Terraform state as sensitive: Entra ID auth to the state storage, no shared keys, private
  endpoint or firewall, versioning and soft delete, and only pipeline identities with access.
- Outputs marked `sensitive` are still in state.

## Review checklist

- [ ] No privileged role assignments to workload identities beyond the resource group they manage
- [ ] Every data service: public network access disabled or firewall-restricted, Entra auth, keys disabled where possible
- [ ] TLS 1.2+ everywhere; HTTPS only
- [ ] Diagnostic settings to the central Log Analytics workspace for every resource that supports them
- [ ] Key Vault: RBAC authorization, purge protection, soft delete retention set
- [ ] Nothing destroyed or replaced unintentionally in the plan
- [ ] Scanner findings fixed or skipped inline with a reason
