---
name: pipeline-supply-chain
description: Harden CI/CD and the software supply chain on GitHub Actions and Azure Pipelines - secretless cloud access with OIDC and workload identity federation, least-privilege tokens, action and task pinning, protected environments, dependency review, SBOMs, build provenance attestations and verification before deploy. Audits existing workflows and pipelines and produces fixes. Use when creating pipelines, reviewing a workflow PR, responding to a supply-chain incident, or working towards SLSA build levels.
license: Apache-2.0
metadata:
  owner: Security Engineering
  version: "1.0"
---

# CI/CD and supply-chain hardening

A pipeline that can deploy to production **is** production. Review it with the same care.

## Controls

| # | Control | GitHub Actions | Azure Pipelines |
|:--|:--|:--|:--|
| 1 | No stored cloud secrets | `azure/login` with OIDC (`id-token: write`) and federated credentials per environment | ARM service connections with workload identity federation |
| 2 | Least-privilege token | Top-level `permissions: {}` or `contents: read`; grant per job | Limit job authorization scope to current project; protect repository access |
| 3 | Separate plan/build from deploy identities | Different federated credentials per environment (`environment:` subject) | One service connection per environment and purpose |
| 4 | Human approval for production | Environments with required reviewers, prevent self-review, deployment branch policy `main` | Environment approvals, branch control, required template, exclusive lock |
| 5 | Pin third-party code | Actions pinned to a full commit SHA (with the version in a comment); Dependabot keeps them current | Marketplace tasks reviewed and allowed per org; versions pinned (`@2`) |
| 6 | Untrusted input is data | Never interpolate `${{ github.event.* }}` into `run:`; pass through `env:`; never `pull_request_target` with checkout of PR code | Do not pass PR titles or branch names into inline scripts unquoted |
| 7 | Dependency risk at PR time | `actions/dependency-review-action` as a required check | `AdvancedSecurity-Dependency-Scanning@1` in the central template |
| 8 | Know what you ship | SBOM per build (SPDX or CycloneDX) stored with the artifact | Same, published as a pipeline artifact |
| 9 | Prove where it came from | `actions/attest-build-provenance` and verify with `gh attestation verify` before deploy | Sign artifacts (for example Notation for container images) and verify in the deploy stage |
| 10 | Runners | GitHub-hosted, or ephemeral self-hosted runners in a dedicated network; never persistent runners on public repos | Microsoft-hosted or Managed DevOps Pools; no shared agents between prod and non-prod |
| 11 | Enforce the shape | Required workflows / rulesets with required status checks; reusable deployment workflows | Extends template + required-template check (`azure-devops-platform:ado-pipeline-templates`) |
| 12 | Audit | Audit log streaming; review environment approvals | Audit log streaming; service connection usage history |

## Auditing existing workflows (brownfield)

For each workflow or pipeline file, list violations of the table with file and line, then fix in
priority order: 1 (secrets) → 4 (approvals) → 2 (permissions) → 6 (injection) → 5 (pinning) → rest.

Quick searches that find most problems:

- Secrets: `AZURE_CREDENTIALS`, `client-secret`, `ARM_CLIENT_SECRET`, storage keys, PATs in variables.
- Injection: `${{ github.event.issue.title }}`, `${{ github.head_ref }}` inside `run:`.
- Over-permission: missing `permissions:` (defaults may be write), `write-all`.
- Unpinned: `uses: owner/action@v` or `@main`.
- Dangerous triggers: `pull_request_target`, `workflow_run` that checks out untrusted refs.

## Example

[templates/build-attest.yml](templates/build-attest.yml) builds, generates an SBOM, attests build
provenance, and verifies the attestation in the deploy job before deploying with OIDC.

## Incident: a dependency or action is compromised

1. Identify affected runs (time window, workflows that used it) and what secrets or tokens those
   runs could reach. With OIDC and no stored secrets, this is usually only the short-lived token.
2. Pin to a known-good SHA or remove; rotate anything that was reachable; review deployments made
   in the window and their attestations.
3. Record the event and add a detection (dependency review rule, allow list change).

## Review checklist

- [ ] No long-lived cloud credentials anywhere in CI/CD
- [ ] Default token permissions read-only; writes granted per job
- [ ] Production deploys need approval and come only from `main`
- [ ] Third-party actions pinned by SHA; tasks and extensions allow-listed
- [ ] No untrusted input interpolated into scripts
- [ ] SBOM and provenance produced for release artifacts and verified before deploy
