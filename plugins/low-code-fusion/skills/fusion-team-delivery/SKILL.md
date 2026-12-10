---
name: fusion-team-delivery
description: Run fusion teams where makers (Power Apps, Power Automate, Copilot Studio) and pro developers (Azure, .NET, TypeScript) deliver one product - decide low-code versus pro-code per capability, design the seams (custom connectors over Azure API Management, Dataverse plugins, PCF components, code apps, Azure Functions), share one backlog, one ALM flow and one definition of done, and avoid the classic failure modes. Use when scoping a business application, when a low-code app outgrows its platform, or when pro-dev teams need to support makers safely.
license: Apache-2.0
metadata:
  owner: Business Applications Platform
  version: "1.0"
---

# Fusion team delivery

Low-code and pro-code are two tools for one product, not two camps. Decide per capability, design
the seams on purpose, and run one delivery process.

## Decide per capability

| Signal | Lean low-code (Power Platform) | Lean pro-code (Azure) |
|:--|:--|:--|
| Users and UX | Internal users, forms, approvals, Teams/Microsoft 365 surfaces | Public or high-traffic users, custom UX, offline-heavy mobile |
| Logic | Workflow, approvals, CRUD over Dataverse, document generation | Complex algorithms, heavy computation, long-running processing |
| Integration | Standard connectors exist | High-volume or low-latency integration, protocols without connectors |
| Data | Dataverse fits (relational, security model, audit) | Analytical, very large volume, or shared with many systems |
| Change | Business users change it often | Changes need deep testing and review |
| Non-functional | Throughput within platform limits and licensing | Strict latency, throughput, or cost per transaction targets |

Record the split for the product as an ADR (`architecture-docs:adr`), listing each capability and
where it lives. Revisit when a signal changes (for example usage grows past platform limits).

## Seams (where low-code meets pro-code)

| Need | Pattern |
|:--|:--|
| Makers call a company API | API in Azure (Container Apps / Functions) behind **API Management**, exposed as a **custom connector** with Entra ID auth; the connector is versioned and moved through ALM |
| Server-side business rules on Dataverse data | **Dataverse plugin** (C#) or low-code plugin; unit-tested; deployed in the solution |
| Reusable UI control | **PCF component** (vendored `pcf` plugin) built and tested by pro devs, used by makers |
| Full-code web app on Power Platform | **Code apps** (vendored `code-apps-preview`) with Power Platform connectors and governance |
| Heavy or async processing | Flow hands off to Azure (Service Bus / Functions) and gets the result back by callback or Dataverse update |
| Agent tools | Copilot Studio actions over custom connectors or MCP servers owned by the pro-dev team |

Pro-dev components ship in the same solution (or a dependent one) so ALM stays single.

## One team, one process

- **One backlog** (`azure-devops-platform:ado-boards-planning`): stories describe user value; tasks
  say maker or developer. Enablers (connectors, environments, pipelines) are backlog items.
- **One ALM flow** (`power-platform-alm`): solutions and code in the same repository or linked
  repositories; PRs reviewed by both a maker lead and a developer where they touch seams.
- **One definition of done:** solution checker clean, tests (Test Engine, unit tests for
  plugins/PCF/APIs), accessibility checked, data policy compliant, documented for support.
- **Roles:** product owner; maker lead (app and flow design, maker standards); pro-dev lead (APIs,
  plugins, PCF, security reviews); platform admin (environments, data policies); champions in the
  business who build within guardrails.

## Failure modes to prevent

- Production apps in the Default environment, owned by one person.
- Flows calling APIs with a personal account connection.
- Business logic duplicated in flows and in code; decide one home per rule.
- Custom connectors created ad hoc in production without versioning.
- Low-code apps pushed past platform limits instead of moving the hot path to Azure.

## Review checklist

- [ ] Capability split recorded as an ADR with reasons
- [ ] Every seam uses a governed pattern (APIM + custom connector, plugin, PCF, code app)
- [ ] One backlog, one ALM flow, one definition of done
- [ ] No personal connections or owners on production components
- [ ] Platform limits and licensing checked for the expected load
