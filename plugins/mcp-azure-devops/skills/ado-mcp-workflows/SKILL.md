---
name: ado-mcp-workflows
description: Work in Azure DevOps through the Azure DevOps MCP Server - pin organization, project and team, read before writing, confirm every create or update, and follow recipes for standups, sprint status, PR review, failed pipeline triage and Advanced Security alerts. Use when the user asks about work items, backlogs, iterations, pull requests, builds, wiki or security alerts in Azure DevOps and the MCP server is connected.
license: Apache-2.0
---

# Azure DevOps through MCP

The `mcp-azure-devops` plugin gives the agent live Azure DevOps tools. Most tools are grouped dispatchers that take an
`action` argument (for example `wit_work_item` with `action: get`). Discover the exact tool list from the server at the
start of the session rather than assuming names.

## 1. Pin the context

1. Confirm the server is connected. If not: `export AZURE_DEVOPS_ORG=<org>`, `az login`, restart the session.
2. List projects, ask which project, then list its teams and ask which team. Boards answers depend on the team's area
   paths and iterations, so never skip the team.
3. Restate `org / project / team` once and use it for every call that follows.

## 2. Read before you write

- Fetch the current state (work item, PR, iteration) before proposing a change, and show the fields you intend to
  change with old and new values.
- **Every write needs an explicit yes from the user**: creating or updating work items, adding comments, linking,
  creating branches or PRs, voting, queueing pipelines, creating iterations. Batch related writes into one
  confirmation ("create these 6 items under Feature 1234?").
- Never close, remove or reassign other people's items without being asked by name.
- Never paste secrets, tokens or customer data into work item fields or PR comments.

## 3. Recipes

**Standup / my work.** Get the user's work items, group by state, flag items with no update in 3+ days and items
blocked or tagged `blocked`. Keep it to one screen.

**Sprint status.** List the team's current iteration, list its work items, then report: committed vs done (count and
story points if the process uses them), items not started past mid-sprint, unassigned items, bugs opened this sprint.

**PR review.** Get the PR, its changes and its threads. Review the diff against the repository's conventions, call out
risk (security, data, breaking API), and draft comments. Post threads or votes only after the user approves each one.

**Failed pipeline triage.** List recent builds for the definition, get the failed build's status and logs, find the
first failing step, and quote the 10-20 log lines that matter. Classify as code, test, infrastructure or flaky, and
propose the fix. Re-queue only if the user asks.

**Advanced Security alerts.** List alerts for the repository filtered by severity, group by rule and file, and turn
them into a ranked fix list. For bulk triage across repos use the `security-findings-triage` skill in the
`security-engineering` plugin.

**Backlog decomposition.** Use the `ado-boards-planning` skill (in `azure-devops-platform`) for epics, features and
stories; it owns the decomposition rules and the CSV fallback.

## 4. When a tool is missing

- If a domain's tools are absent, the `-d` list in `.mcp.json` excludes it; say which domain to add.
- If calls fail with authorization errors, the signed-in account lacks the Azure DevOps permission; the server cannot
  grant more than the user has.

## Checklist

- [ ] Org, project and team pinned and restated
- [ ] Current state read before any change
- [ ] Every write confirmed by the user
- [ ] No secrets in work items, comments or PRs
