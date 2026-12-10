---
name: power-platform-alm
description: Set up application lifecycle management for Power Platform and Copilot Studio solutions - environment flow (dev, build, test, prod), solution layering, source control of unpacked solutions, Azure Pipelines with Power Platform Build Tools v2 (or GitHub Actions and pac CLI), solution checker as a quality gate, deployment settings files for connection references and environment variables, managed-only downstream, and secretless service principals with workload identity federation. Use for new ALM setups, moving makers off manual export/import, or fixing a brownfield tenant where production holds unmanaged customizations.
license: Apache-2.0
metadata:
  owner: Business Applications Platform
  version: "1.0"
---

# Power Platform ALM

Solutions are the unit of deployment. Source control is the source of truth. Only **managed**
solutions go downstream, and only a pipeline imports them.

```text
Dev (unmanaged, per maker or per team) ─► export + unpack ─► Git (PR, review)
                                                       │
            Build: pack managed ─► solution checker ─► artifact
                                                       │
                           Test (managed) ─► [approval] ─► Prod (managed)
```

| File | Purpose |
|:--|:--|
| [templates/export-solution.yml](templates/export-solution.yml) | Export from dev, unpack, and open a PR with the change |
| [templates/release-solution.yml](templates/release-solution.yml) | Pack managed, run solution checker, import to test and prod with approvals |
| [templates/deployment-settings.json](templates/deployment-settings.json) | Connection references and environment variables per target environment |

## Environments

- **Dev:** one per team (or per maker for complex work), Managed Environment, unmanaged solutions.
- **Build/validation:** a clean environment where the pipeline imports to prove the solution
  installs; reset regularly.
- **Test / UAT and Prod:** managed solutions only; makers have no customization rights;
  Managed Environment with solution checker enforcement.
- Use a **publisher** with your organization prefix, never the default publisher.

## Identity (no secrets)

Create one app registration (or managed identity where supported) per environment tier, register
it as an **application user** in each Dataverse environment with a least-privilege security role,
and create **Power Platform** service connections using **workload identity federation**: copy the
issuer and subject the service connection shows into a federated credential on the app
registration. Tasks use `authenticationType: PowerPlatformSPN` with that connection. On GitHub,
use `pac auth create` with federated credentials or the Power Platform actions with OIDC.

## Source control

- Unpack solutions (`PowerPlatformUnpackSolution@2` or `pac solution unpack`) into
  `solutions/<SolutionName>/src`, commit through PRs; review diffs of flows, apps (canvas app
  sources), tables and security roles.
- Never commit secrets: environment variable **values** for secrets come from Key Vault-backed
  environment variables; deployment settings hold IDs, not secrets.
- Version the solution in the pipeline (`PowerPlatformSetSolutionVersion@2` with a build-based
  number), not by hand.
- Dataverse native Git integration and in-product **Pipelines for Power Platform** are valid,
  simpler choices for maker-led teams; use the Azure DevOps/GitHub route when you need code
  review, multiple solutions with dependencies, or pro-code components (PCF, plugins).

## Quality gates

- **Solution checker** (`PowerPlatformChecker@2`) fails the build on critical or high issues
  (`ErrorLevel: HighIssueCount`, `ErrorThreshold: 0`); results publish as SARIF.
- Import into the build environment must succeed.
- Automated tests where they exist (Power Apps Test Engine for canvas apps, flow test runs).
- Copilot Studio agents in the solution: run the evaluation set before release
  (`copilot-studio-enterprise`).

## Deployment settings

Generate the file from the solution (`pac solution create-settings --solution-zip <zip>
--settings-file deployment-settings.json`), then keep one copy per target environment with the
connection IDs and environment variable values for that environment. Import with
`UseDeploymentSettingsFile: true`. Connections themselves are created once per environment by
an owner (or service account) and shared with the application user.

## Brownfield: unmanaged in production

1. Inventory solutions per environment (managed vs unmanaged, publisher, layers) with
   `pac solution list` or the `dataverse` plugin.
2. Capture the current production customizations into a dev environment and source control
   (export unmanaged from prod **once**, import into dev, unpack).
3. Build managed from source and import into a copy of prod first; check solution layers so the
   managed layer wins and the unmanaged layer can be removed.
4. Remove the unmanaged layer in prod in a maintenance window; from now on only the pipeline imports.
5. Remove maker customization rights in prod.

## Review checklist

- [ ] Custom publisher with organization prefix
- [ ] Source control holds unpacked solutions; changes arrive by PR
- [ ] Only managed solutions in test and prod, imported only by the pipeline
- [ ] Service connections use workload identity federation; app users have least-privilege roles
- [ ] Solution checker gate with zero critical/high; build import succeeds
- [ ] Deployment settings per environment; no secrets in the repository
