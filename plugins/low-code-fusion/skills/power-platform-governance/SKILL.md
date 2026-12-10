---
name: power-platform-governance
description: Govern a Power Platform and Copilot Studio tenant - environment strategy and routing, Managed Environments, data (DLP) policies with connector classification and endpoint filtering, environment groups and rules, tenant settings that restrict environment creation, security groups on environments, inventory and monitoring, and the operating model for makers. Works for new tenants (greenfield) and tenants that grew without rules (brownfield discovery, risk triage and phased lock-down). Use when setting up or auditing Power Platform governance, or before enabling Copilot Studio broadly.
license: Apache-2.0
metadata:
  owner: Business Applications Platform
  version: "1.0"
---

# Power Platform governance

Governance should make the safe path the easy path for makers: a place to build, clear rules,
and a route to production. Use [templates/governance-baseline.md](templates/governance-baseline.md)
to record the decisions.

## Environment strategy

| Environment type | Purpose | Who creates it | Data policy |
|:--|:--|:--|:--|
| **Default** (renamed "Personal productivity") | Personal productivity only | Exists | Strict: business connectors only (Microsoft 365, Dataverse) |
| **Developer** (personal) | Individual learning and prototypes; makers routed here instead of Default | Makers, via environment routing | Developer policy |
| **Team dev / test / prod** | Applications with an owner and ALM (`power-platform-alm`) | Platform team on request | Per application tier |
| **Sandbox / trial** | Time-boxed experiments | Restricted to admins | Strict |

Rules: Managed Environments for every non-default environment; each environment secured by a
security group; environment groups by business unit or tier with rules applied to the group;
tenant setting restricts production and trial environment creation to admins; environment
routing sends new makers to personal developer environments.

## Data (DLP) policies

- **Tenant-wide baseline** policy for all environments: Business group (Microsoft 365, Dataverse,
  SharePoint, approved line-of-business connectors), Non-business group (personal/social), and
  **Blocked** (everything you do not need, especially connectors that move data out of the tenant).
  Set the default group for new connectors to Blocked or Non-business.
- **Environment-specific** policies loosen rules only where an application needs it, for a named
  owner, documented in the baseline.
- Use **connector action control** and **endpoint filtering** (HTTP, SQL, Azure Blob) to allow only
  specific actions and hosts.
- **Custom connectors:** classify by URL pattern; publish custom connectors through ALM from a
  pro-dev team (`fusion-team-delivery`), not built ad hoc in production.
- Copilot Studio: data policies also govern agent knowledge sources, channels, and whether
  agents require authentication; block unauthenticated agents outside approved environments.

## Managed Environment settings to turn on

Sharing limits (no sharing with "Everyone" for canvas apps and agents, limited group sizes),
solution checker enforcement (block on import), usage insights digest to admins, maker welcome
content linking to the internal guidance, and IP firewall / customer-managed keys for
environments with restricted data.

## Monitor and inventory

Use the Power Platform admin center inventory and monitoring, plus the CoE Starter Kit if adopted,
to track: environments, apps, flows, agents, makers, connectors used, orphaned resources (owner
left), and policy violations. Review monthly with business-unit champions.

## Brownfield: a tenant that grew without rules

1. **Discover (read-only):** list environments, their type, security group, DLP coverage, and
   resource counts; list apps, flows and agents by owner and connector; find orphaned resources
   and resources shared with everyone. `pac admin list` and the admin center inventory help; the
   vendored `power-platform` plugins can read details.
2. **Triage by risk:** data leaving the tenant through non-business connectors, broad sharing,
   unauthenticated agents, production-critical apps in Default, orphans.
3. **Communicate before enforcing:** notify owners with what changes and when; offer the target
   environment and help moving solutions (`power-platform-alm`).
4. **Phase the lock-down:** tenant baseline DLP in a mode that affects few resources first (check
   impact before applying), then Managed Environments, then sharing limits, then environment
   creation restrictions.
5. **Move critical apps out of Default** into owned environments with ALM.

## Review checklist

- [ ] Environment strategy and routing in place; Default limited to personal productivity
- [ ] Tenant-wide DLP baseline with new connectors defaulting to Blocked or Non-business
- [ ] Managed Environments with sharing limits and solution checker enforcement
- [ ] Environment creation restricted; every environment secured by a group and has an owner
- [ ] Copilot Studio agents require authentication unless explicitly approved
- [ ] Monthly inventory review; orphans reassigned or removed
