---
name: ado-boards-planning
description: Plan work in Azure Boards through the Azure DevOps MCP server - decompose a goal, PRD or migration scope into epics, features and user stories with acceptance criteria and estimates, set up area paths and iterations, plan a sprint against team capacity, and keep the backlog healthy. Shows the full plan and asks for confirmation before creating or changing any work item. Use for greenfield product planning, brownfield modernization backlogs, sprint planning, and backlog grooming.
license: Apache-2.0
metadata:
  owner: Platform Engineering
  version: "1.0"
---

# Azure Boards planning with the Azure DevOps MCP server

Work through the Azure DevOps MCP server (`mcp-azure-devops` plugin). Read freely; **write only
after the user has seen and approved the exact list of changes**.

## Before anything else

1. **Check the tools.** List the MCP server's tools. Recent server versions group operations
   into tools with an `action` argument (for example `wit_work_item` with `get`, `get_batch`,
   `my`, `list_comments`, and `work_iteration_write` with `create` and `assign`); older versions
   expose one tool per operation. Use whatever the connected server offers; never guess a tool name.
2. **Pin the context:** organization, project, team. If the user did not say, ask once; then use
   the project and team listing tools (`core_list_projects`, `core_list_project_teams`).
3. **Learn the process.** Read one existing work item of each type the plan will create, or the
   process configuration: Agile uses Epic → Feature → User Story → Task; Scrum uses Epic →
   Feature → Product Backlog Item → Task; Basic uses Epic → Issue → Task. Required custom fields
   and allowed states come from the process; read them, do not assume.

For read-only summaries use the vendored Microsoft skills: `azure-devops:boards-backlog-summary`,
`azure-devops:boards-team-active-work`, `azure-devops:boards-work-item-summary`,
`azure-devops:work-iterations`.

## Decompose a goal into a backlog

From a goal, PRD, architecture decision or brownfield assessment, produce a plan in this shape
and show it as a table before creating anything:

```text
Epic: <outcome, measurable>                                    [area] [target iteration range]
  Feature: <capability a user can observe>                     value · risk · T-shirt size
    Story: As a <persona>, I want <capability>, so that <benefit>
      Acceptance criteria (Given / When / Then, 2–5 each)
      Estimate (story points), tags, dependencies (predecessor/successor links)
```

Rules for a good backlog:

- **Vertical slices.** Each story delivers something testable end to end; split by workflow
  step, business rule, data variation or interface, not by layer ("build the API" is not a story).
- **INVEST** and small: a story fits in half a sprint. Split anything estimated above 8 points.
- **Acceptance criteria are tests.** Include negative cases and non-functional criteria where
  they matter (performance budget, accessibility, audit logging).
- **Enablers are explicit.** Pipelines, landing zone, identities, observability and security
  controls are features too, tagged `enabler`, so they are planned, not discovered late.
- **Brownfield backlogs** carry discovery spikes (time-boxed, with a question to answer), parity
  stories (behaviour to preserve, with characterisation tests), and decommission stories (turn
  off the old thing), not just new features.
- Link everything: stories to features to epics (parent links), and dependencies between items.

## Create, after confirmation

1. Show the full table: type, title, parent, area, iteration, estimate, tags. Ask: "Create these
   N work items in <project>?" Wait for an explicit yes.
2. Create top-down (epics, then features, then stories) so parent IDs exist; set parents as you
   go. Prefer batch operations where the server offers them.
3. Report what was created with IDs and links, and anything that failed with the reason. Do not
   retry a failed write silently.

**Without the MCP server** (or for a large initial load, up to 1,000 items per file), write the
plan as a CSV in the shape of [templates/backlog.csv](templates/backlog.csv): `Title 1`, `Title 2`,
`Title 3` columns create the parent-child hierarchy, and rich-text fields such as acceptance
criteria take HTML. Import it from **Boards > Queries > Import work items**, review, then save.

## Iterations and areas

- Iterations: agree the cadence (for example 2-week sprints from a start date), create them at
  the project level, then assign them to the team. Confirm before creating; never delete
  iterations that contain work items.
- Areas: one area per team, set as the team default. When areas are managed as code
  (`ado-project-as-code`), change them there, not through the MCP server.

## Sprint planning

1. Read the team's capacity for the iteration (days off, capacity per day per activity) and
   the velocity of the last 3–6 iterations.
2. Propose a sprint from the top of the ordered backlog: stop at ~80% of average velocity,
   keep dependencies together, include enablers and at least one quality or debt item.
3. Flag stories that are not ready: no acceptance criteria, unestimated, blocked, or too large.
4. Show the proposal; on confirmation set the iteration path on the chosen items.

## Backlog health review (read-only)

Report, with item links: stories without acceptance criteria or estimates; items with no parent;
items in progress for more than two iterations; bugs older than 90 days by severity; features
with no remaining open stories but not closed. Suggest actions; change nothing unless asked.
