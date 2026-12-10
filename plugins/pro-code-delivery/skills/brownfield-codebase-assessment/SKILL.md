---
name: brownfield-codebase-assessment
description: Assess an existing codebase from evidence before changing it - map architecture and runtime dependencies, framework and library versions with end-of-support dates, build and test health, change hotspots, security exposure (secrets, vulnerable packages, weak crypto), configuration and data stores, and readiness for Azure hosting. Produces a scored assessment report with risks and quick wins. Use when inheriting a system, scoping a migration or modernization, estimating work, or onboarding a team to unfamiliar code.
license: Apache-2.0
metadata:
  owner: Developer Platform
  version: "1.0"
---

# Brownfield codebase assessment

Read before you write. Every statement in the report cites evidence: a file path, a command
output, a metric. Mark anything inferred as an assumption.

## 1. Recon (fast, read-only)

- Languages, frameworks and versions: project files (`*.csproj`, `pom.xml`, `build.gradle`,
  `package.json`, `requirements*.txt`, `go.mod`), Dockerfiles, CI files.
- Entry points: web hosts, controllers, functions, schedulers, message consumers, CLI tools.
- Runtime dependencies: databases, queues, caches, file shares, external APIs; from configuration
  files, connection strings (never print secret values), IaC and code.
- How it is built, tested and deployed today: pipelines, scripts, manual steps from the README.

For large Java or .NET estates, the vendored `github-copilot-modernization` skills
(`project-recon`, `analyzing-architecture`, `dependency-map`, `assessment`) produce structured
outputs to feed this report; `deep-wiki:wiki-architect` documents the structure for the team.

## 2. Measure

| Area | Evidence to gather |
|:--|:--|
| Build | Does it build from a clean clone with documented steps? Time? Warnings? |
| Tests | Test projects, pass rate, coverage if available, flaky tests; are there integration tests? |
| Hotspots | Files with the most commits in 12 months × size or complexity (`git log --format= --name-only` counts); these are where change is expensive and risky |
| Ownership | Contributors per area in the last year; bus factor |
| Dependencies | Outdated and vulnerable packages (`dotnet list package --vulnerable --include-transitive`, `npm audit`, `mvn dependency-check` or the platform scanners) |
| End of support | Runtime and framework EOL dates (.NET, Java, Node, Python, OS images) |
| Security | Hard-coded secrets (scan history, not just HEAD), weak crypto, SQL built by concatenation, missing authZ checks, outdated TLS |
| Configuration | Environment-specific values in code, config transforms, machine-specific paths |
| Data | Schemas, migrations approach, stored procedures with business logic, data volume |
| Cloud readiness | Local file system state, in-memory session, Windows-only dependencies, COM/GAC, fixed IPs, cron on the host, licensing tied to hardware |

## 3. Score

Rate each area 1 (blocking) to 5 (healthy) with one sentence of evidence. Use
[templates/assessment-report.md](templates/assessment-report.md). Overall readiness is the
**lowest** of build, tests, security and end-of-support, not the average.

## 4. Risks and quick wins

- **Risks:** what could break or block change (no tests around a hotspot, EOL runtime, secrets in
  history, undocumented manual deployment step).
- **Quick wins (≤ 1 week each):** add a CI build, add characterisation tests around the top
  hotspot, remove secrets and rotate, upgrade a vulnerable package, add health checks and
  Application Insights.

## 5. Hand-off

The report feeds `modernization-roadmap`. Create backlog items for quick wins after confirmation.
If the team will keep working in this code, generate an onboarding guide
(`deep-wiki:wiki-onboarding`) from the same evidence.

## Review checklist

- [ ] Every finding cites a file, command or metric
- [ ] Runtime dependencies listed with how the code reaches them
- [ ] EOL dates and vulnerable packages listed with versions
- [ ] Git history checked for secrets, not only the current tree
- [ ] Scores justified; overall readiness = weakest critical area
- [ ] Quick wins are small, concrete and owned
