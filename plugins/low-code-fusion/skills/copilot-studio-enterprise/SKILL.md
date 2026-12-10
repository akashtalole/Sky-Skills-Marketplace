---
name: copilot-studio-enterprise
description: Design, secure, evaluate and release Microsoft Copilot Studio agents at enterprise scale - scope and success measures, topic versus generative orchestration, grounded knowledge with permissions, tools and connectors through governed actions and MCP servers, Entra ID authentication, data policies, responsible AI and content moderation, evaluation sets, analytics, and solution-based ALM across environments. Use when planning a new agent, reviewing one before production, or bringing makers' agents under governance.
license: Apache-2.0
metadata:
  owner: Business Applications Platform
  version: "1.0"
---

# Copilot Studio agents for the enterprise

For hands-on authoring, cloning, testing and troubleshooting agents, use the vendored
`copilot-studio` plugin (and its specialised authoring, management, test and troubleshooting
agents) and `mcs-assistant`. This skill is the **design and release standard** those agents must meet.

## 1. Scope before building

Write an agent brief ([templates/agent-brief.md](templates/agent-brief.md)): users and channel,
the top 10 questions or tasks with expected answers, what the agent must **not** do, data
sources and their classification, actions it may take, success measures (resolution rate,
escalation rate, CSAT, deflection), and the human hand-off path.

## 2. Design

- **Orchestration:** generative orchestration for open-ended help over knowledge and tools;
  explicit topics for regulated or transactional flows (identity checks, payments, HR cases)
  where the steps must be exact. Most enterprise agents combine both.
- **Knowledge:** prefer sources that enforce the user's permissions (SharePoint, Dataverse,
  Microsoft Graph connectors) with user authentication, so answers never include documents the
  user cannot open. Curate: fewer, authoritative sources beat whole sites.
- **Tools / actions:** Power Platform connectors, flows, custom connectors to APIs behind API
  Management, or MCP servers. Every action that changes data asks for confirmation and runs with
  the least privilege; never embed shared admin credentials in a connection.
- **Child agents and multi-agent:** split by domain when instructions or tools grow large.
- **Instructions:** concise, testable rules; tone; refusal and escalation behaviour; citation
  requirement for knowledge answers.

## 3. Security and compliance

- Authentication: **Microsoft Entra ID** for internal agents; no anonymous access to internal
  knowledge. Channel security (Teams, Microsoft 365 Copilot, website with secure token).
- Data policies (`power-platform-governance`) allow only the connectors, knowledge sources and
  channels the agent needs.
- Content moderation level set deliberately; prompt-injection risk considered for knowledge and
  tool output (do not let retrieved text trigger actions without confirmation).
- Audit: agent activity is captured in Microsoft Purview audit; transcripts retention per policy.
- Threat model for agents with actions (`security-engineering:threat-model-stride`, AI section).

## 4. Evaluate

- Build an **evaluation set** from the brief: questions with expected answers or behaviours,
  including out-of-scope, adversarial (prompt injection, data exfiltration attempts) and
  permission-boundary cases (a user who must not see a document).
- Run it before every release and compare with the previous version; block release on
  regressions in safety or permission cases. The `copilot-studio` plugin's test agent can run
  suites against a published agent.

## 5. Release (ALM)

- Build the agent **inside a solution** in a dev environment; move it with `power-platform-alm`
  (managed downstream, deployment settings for connection references and environment variables).
- Separate dev, test and prod agents; publish only from the pipeline-imported prod version.
- After release, watch analytics: resolution, escalation, abandon rates, unanswered questions,
  and feed them back into knowledge and topics.

## Review checklist

- [ ] Agent brief with scope, exclusions, success measures and hand-off
- [ ] Knowledge sources curated and permission-trimmed; answers cite sources
- [ ] Every data-changing action confirms with the user and uses least privilege
- [ ] Entra ID authentication; data policies restrict connectors, knowledge and channels
- [ ] Evaluation set (including adversarial and permission cases) passes before release
- [ ] Agent lives in a solution and moves through the pipeline
