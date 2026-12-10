---
name: ado-pipeline-templates
description: Design and maintain the central Azure Pipelines templates repository - an extends template that every pipeline must use, with mandatory build, test and security scanning (GitHub Advanced Security for Azure DevOps CodeQL and dependency scanning), compile-time rejection of disallowed tasks, deployment jobs on protected environments, and the required-template check that enforces it. Use when standardising pipelines across teams, onboarding a repository to the templates, migrating classic release pipelines to YAML, or reviewing a pipeline for compliance.
license: Apache-2.0
metadata:
  owner: Platform Engineering
  version: "1.0"
---

# Central pipeline templates for Azure DevOps

Pipelines are code that runs with production credentials, so the platform owns their outer
shape. Teams own only what they put into it. This uses Azure Pipelines **extends templates** for
structure and the **required template** check for enforcement.

| File | Purpose |
|:--|:--|
| [templates/secure-pipeline.yml](templates/secure-pipeline.yml) | The extends template in the central repository |
| [templates/azure-pipelines.yml](templates/azure-pipelines.yml) | A team pipeline that extends it |

## Repository layout (Platform/pipeline-templates)

```text
pipelines/
  extends/secure-pipeline.yml      # the only template production checks allow
  extends/terraform-pipeline.yml   # the Terraform flow (terraform-platform:terraform-ado-pipeline)
  steps/                           # include templates: dotnet-build.yml, node-build.yml, sbom.yml …
  jobs/
CHANGELOG.md
tests/                             # sample pipelines run on every PR to this repository
```

- Protect `main` here more strictly than anywhere else: 2 platform reviewers, build validation
  that runs the sample pipelines in `tests/`.
- Teams reference `ref: refs/heads/main`, which is what the required-template check names. A
  breaking change gets a **new file** (`extends/secure-pipeline-v2.yml`), added as a second
  `required_template` on the checks during the migration window, then the old one is removed.
- Changes are announced in `CHANGELOG.md`; the templates are themselves versioned code.

## What the extends template must enforce

1. **Fixed stages:** build, test and scan first; deployment stages only after, only from `main`.
2. **Mandatory scanning:** `AdvancedSecurity-Dependency-Scanning@1` always; CodeQL through
   `AdvancedSecurity-Codeql-Init@1` / `-Analyze@1` when the repository does not use CodeQL
   default setup. Secret scanning push protection is a repository setting, not a step.
3. **No deploying from build:** team `buildSteps` are re-emitted key by key; Azure deployment
   tasks produce an invalid key, so the pipeline **fails to compile**. Extend the deny list as
   needed (for example tasks that open network tunnels or call arbitrary REST endpoints).
4. **Deployments are deployment jobs** on Azure DevOps environments, so approvals, branch control,
   exclusive lock and the required-template check all apply (`ado-project-as-code` creates them).
5. **Pools are a fixed list** (`values:`), so teams cannot point production steps at an agent pool
   the platform does not manage.

Keep the template small. Shared build logic belongs in `steps/` include templates that teams may
call inside `buildSteps`; the extends template is the policy, not a build system.

## Enforcement

Add a **required template** check (and branch control on `refs/heads/main`) to every production
environment and production service connection. In `ado-project-as-code` this is
`azuredevops_check_required_template` with `repository_name = "Platform/pipeline-templates"`,
`repository_ref = "refs/heads/main"`, `template_path = "pipelines/extends/secure-pipeline.yml"`.
A pipeline that does not extend the template can still build, but cannot touch production.

Also set at organization or project level: limit job authorization scope to the current project,
protect access to repositories in YAML pipelines, disable creation of classic build and release
pipelines, and restrict which pipelines may use each service connection.

## Onboarding a repository (brownfield)

1. Read the existing pipeline (YAML or classic export). List: build steps, tests, artifacts,
   deployment targets, service connections, variable groups, manual gates.
2. Map each part: build and test steps go into `buildSteps`; each deployment target becomes an
   entry in `deployments` with its environment; manual gates become environment approvals;
   secrets move to Key Vault-linked variable groups.
3. Open a PR with the new `azure-pipelines.yml`. The PR run proves the build and scans; the first
   `main` run proves deployments to dev.
4. Retire the old pipeline (disable, then delete after one release) and remove its direct
   permissions on service connections.

Classic release pipelines: export the stages and tasks, then rebuild them as deployment stages.
Do not try to keep release-pipeline variables; reintroduce only what is needed.

## Review checklist for a team pipeline

- [ ] `extends:` the central template from `refs/heads/main`; no top-level `stages:` or `jobs:`
- [ ] No inline secrets; variable groups link Key Vault
- [ ] Every deployment targets an environment; production environment has approvals and checks
- [ ] Service connections are environment-specific and use workload identity federation
- [ ] Tests publish results; the build fails on test failure
- [ ] Old pipelines for the same repository disabled
