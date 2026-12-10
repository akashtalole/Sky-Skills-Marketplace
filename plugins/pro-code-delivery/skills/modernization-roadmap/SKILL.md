---
name: modernization-roadmap
description: Turn a codebase or portfolio assessment into a phased modernization roadmap on Azure - choose rehost, replatform, refactor, rebuild, replace or retire per component, slice the change with the strangler fig pattern behind a facade, sequence work by risk and value, plan framework upgrades (for example .NET Framework to modern .NET, Java 8 to 21) with GitHub Copilot modernization tooling, protect behaviour with characterisation tests, and define milestones and exit criteria. Use after a brownfield assessment, when planning a migration to Azure, or when a legacy system blocks delivery.
license: Apache-2.0
metadata:
  owner: Developer Platform
  version: "1.0"
---

# Modernization roadmap

Modernize for an outcome (release frequency, cost, risk, a deadline such as end of support),
never for its own sake. Every phase must leave the system **working in production**.

## 1. Inputs

- Assessment report (`brownfield-codebase-assessment`) or a portfolio inventory.
- Business drivers with dates and numbers: end-of-support deadline, datacentre exit, cost target,
  lead time target, compliance finding.
- Constraints: freeze periods, team capacity and skills, budget, data migration windows.

## 2. Decide per component

| Strategy | When | Azure target examples |
|:--|:--|:--|
| **Retire** | Unused or duplicated (check traffic and owners) | — |
| **Replace** | Commodity capability available as SaaS or platform service | Microsoft 365, Dynamics 365, Power Platform (`low-code-fusion`) |
| **Rehost** | Deadline-driven, low change rate, works fine | Azure VMs, Azure VMware Solution, SQL Managed Instance |
| **Replatform** | Small changes unlock managed services | App Service, Container Apps, Azure SQL, PostgreSQL Flexible Server |
| **Refactor** | High change rate, hotspots slow delivery | Modern .NET / Java on Container Apps or AKS, decomposed along seams |
| **Rebuild** | Code cannot be saved and the capability is core | New service (`greenfield-service-blueprint`) |

Record the decision per component in a table with the reason and the driver it serves. The
vendored `azure:azure-cloud-migrate` and `github-copilot-modernization:create-modernization-plan`
skills help with target mapping and detailed plans.

## 3. Slice with the strangler fig

1. Put a **facade** in front of the legacy system (Azure Front Door, Application Gateway or API
   Management routes), so traffic can move route by route.
2. Pick the first slice: high value, low coupling, clear data ownership. Build it new, route a
   small share of traffic, compare, then move all of it.
3. **Data:** each slice owns its data. Use change data capture or events to keep legacy and new
   stores in step during the transition; never two writers to one table without a plan.
4. Repeat; remove legacy code paths as their traffic reaches zero. Decommissioning is a planned
   deliverable, not an afterthought.

## 4. Framework and runtime upgrades

- Protect behaviour first: characterisation tests around the affected code
  (`github-copilot-modernization:create-test-baseline`).
- Upgrade in small, releasable steps (one major version at a time where tooling requires it);
  use the vendored upgrade skills (`dotnet-upgrade:*`, GitHub Copilot app modernization) and
  review every automated change.
- Replace platform-specific APIs (System.Web, WCF server, Windows registry, GAC) with supported
  equivalents; record each replacement as an ADR when it changes behaviour.
- Run the security fixes on the way (`github-copilot-modernization:cve-remediation`).

## 5. Sequence and milestones

Order phases by: deadline-driven items first, then enablers (CI/CD, tests, observability,
landing zone), then slices by value ÷ risk. Each phase has:

- Scope (components, routes), strategy, owner team.
- **Exit criteria** that are measurable: traffic share on new path, error rate and latency within
  budget, legacy component switched off, cost per transaction.
- Rollback plan (route back through the facade).

Use [templates/roadmap.md](templates/roadmap.md). Create epics and features from it with
`azure-devops-platform:ado-boards-planning` after confirmation.

## Review checklist

- [ ] Drivers stated with dates and numbers; each component decision traces to a driver
- [ ] Enablers (pipeline, tests, observability, landing zone) scheduled before risky slices
- [ ] Each slice reversible through the facade; data ownership defined
- [ ] Characterisation tests before upgrades; automated changes reviewed
- [ ] Every phase has measurable exit criteria and a decommission step
