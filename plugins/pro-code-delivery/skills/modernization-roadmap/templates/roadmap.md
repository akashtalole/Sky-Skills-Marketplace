# Modernization roadmap: <system or portfolio>

## Drivers

| Driver | Measure | Target | Deadline |
|:--|:--|:--|:--|
| .NET Framework 4.6.2 end of support | Components on unsupported runtime | 0 | YYYY-MM-DD |
| Lead time for changes | Median PR-to-production | < 1 day | |

## Decisions per component

| Component | Strategy | Target | Reason (driver) | Owner |
|:--|:--|:--|:--|:--|
| Customer portal | Refactor (strangler) | Container Apps + Azure SQL | Hotspot, slow releases | |
| Batch reports | Replace | Power BI / Fabric | Commodity reporting | |
| Legacy FTP import | Retire | — | No traffic in 6 months | |

## Phases

### Phase 0 — Enablers (weeks 1–4)

- CI build and tests for the legacy system; characterisation tests around hotspots
- Landing zone, pipelines, observability for new components
- Facade (Front Door / API Management) in front of the legacy system

Exit criteria: all legacy traffic flows through the facade; legacy builds in CI.

### Phase 1 — First slice: <capability> (weeks 5–10)

- Build new service; CDC from legacy tables it reads
- Route 5% → 50% → 100% of `/<route>` traffic

Exit criteria: 100% traffic on the new path for 2 weeks, error rate ≤ legacy, p95 latency ≤ ___;
legacy code path removed.

### Phase 2 — …

## Risks

| Risk | Likelihood | Impact | Mitigation |
|:--|:--|:--|:--|

## Rollback

Per slice: route back through the facade; data sync direction reversible until exit criteria met.
