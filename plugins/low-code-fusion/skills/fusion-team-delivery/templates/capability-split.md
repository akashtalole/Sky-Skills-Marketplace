# ADR-NNNN: Low-code / pro-code split for <product>

Status: proposed | accepted   Date: YYYY-MM-DD   Deciders: product owner, maker lead, pro-dev lead, platform admin

## Context

What the product does, who uses it, expected load and growth, data classification, and the
platform limits and licensing that apply.

## Decision

| Capability | Lives in | Pattern / seam | Owner | Reason (signals) |
|:--|:--|:--|:--|:--|
| Expense submission and approval | Power Apps (model-driven) + Power Automate | Dataverse tables, approvals | Maker lead | Internal users, workflow, frequent business changes |
| Receipt OCR and policy scoring | Azure Functions + Azure AI Document Intelligence | Custom connector via API Management | Pro-dev lead | Computation, external AI service, latency |
| Finance posting | Azure Container Apps API | Service Bus from flow; result written back to Dataverse | Pro-dev lead | High volume, transactional integrity |
| Employee Q&A | Copilot Studio agent | SharePoint knowledge, custom connector actions | Maker lead | Conversational help over policy documents |

## Consequences

- Seams to build and own (connectors, APIs, plugins) and their versioning.
- ALM: one solution plus dependent solution for pro-dev components; one pipeline.
- Revisit when: monthly volume > ___, or a capability needs ___.
