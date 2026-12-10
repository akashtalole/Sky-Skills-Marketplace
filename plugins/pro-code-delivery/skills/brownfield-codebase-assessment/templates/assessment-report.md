# Codebase assessment: <system>

| | |
|:--|:--|
| Repository / commit | |
| Assessed by / date | |
| Scope | |

## Summary

Two or three sentences: what the system is, its overall readiness, the top risk, and the
recommended next step.

**Overall readiness:** _/5 (weakest of build, tests, security, end of support)

## System overview

- Purpose and users:
- Components and entry points:
- Runtime dependencies:

```mermaid
flowchart LR
  user[Users] --> web[Web app]
  web --> db[(SQL Server)]
  web --> share[[File share]]
  job[Nightly job] --> db
```

## Technology and support

| Component | Current version | Latest supported | End of support | Notes |
|:--|:--|:--|:--|:--|
| .NET Framework / .NET | | | | |
| Database | | | | |
| OS / base image | | | | |

## Scores

| Area | Score (1–5) | Evidence |
|:--|:--|:--|
| Build | | |
| Tests | | |
| Code health / hotspots | | |
| Dependencies | | |
| End of support | | |
| Security | | |
| Configuration | | |
| Data | | |
| Cloud readiness | | |
| Operability (logs, metrics, health) | | |

## Hotspots

| File / area | Commits (12 mo) | Size / complexity | Tests? | Owner(s) |
|:--|--:|:--|:--|:--|

## Risks

| ID | Risk | Evidence | Impact | Mitigation |
|:--|:--|:--|:--|:--|

## Quick wins

| ID | Action | Effort | Benefit |
|:--|:--|:--|:--|

## Assumptions and open questions

-
