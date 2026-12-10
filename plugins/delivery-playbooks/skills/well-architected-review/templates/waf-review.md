# Well-Architected review: <workload>

| | |
|:--|:--|
| Date / reviewers | |
| Workload owner | |
| Criticality | |
| Scope (subscriptions, components) | |
| Next review | |

## Critical flows and targets

| Flow | Availability SLO | Latency target (p95) | RPO | RTO |
|:--|:--|:--|:--|:--|

## Scores

| Pillar | Score (1–5) | Summary |
|:--|:--|:--|
| Reliability | | |
| Security | | |
| Cost optimization | | |
| Operational excellence | | |
| Performance efficiency | | |

## Findings

| ID | Pillar | Risk | Finding | Evidence | Recommendation | Effort | Owner | Work item |
|:--|:--|:--|:--|:--|:--|:--|:--|:--|
| R1 | Reliability | High | App Service plan not zone-redundant | `infra/app.tf:12` (`zone_balancing_enabled` unset) | Enable zone redundancy (requires Premium v3, 3+ instances) | M | | |

## Trade-offs

| Decision | Improves | Costs | ADR |
|:--|:--|:--|:--|

## Evidence sources

- Resource Graph queries:
- Advisor / Defender exports:
- Dashboards:
