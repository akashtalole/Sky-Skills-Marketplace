# Walking skeleton: definition of done

Service: ______  Owner team: ______  Date: ______

## Decisions

- [ ] ADR-0001 hosting model (with alternatives considered)
- [ ] ADR-0002 data store(s) and messaging
- [ ] ADR-0003 API style and versioning
- [ ] Quality attributes recorded: availability ___, p95 latency ___, RPO ___, RTO ___

## Code and repository

- [ ] Repository created through the platform (policies, CODEOWNERS, templates applied)
- [ ] One deployable per folder under `src/`; unit and integration test projects
- [ ] Health endpoints (`/health/live`, `/health/ready`) and graceful shutdown
- [ ] OpenAPI contract committed and published
- [ ] README: run locally, test, deploy, on-call contact

## Security

- [ ] Managed identity for all Azure access; RBAC data-plane roles in IaC
- [ ] Secrets in Key Vault only; app settings use Key Vault references
- [ ] AuthN/AuthZ on every endpoint; input validation
- [ ] Threat model in `docs/threat-model.md`; open mitigations in the backlog
- [ ] Dependency and code scanning in the pipeline, no high findings open

## Delivery

- [ ] Infrastructure as code under `infra/`, per-environment variables, plan reviewed in PR
- [ ] Pipeline extends the central template / reusable workflow; OIDC to Azure
- [ ] Dev deploys on merge to `main`; prod requires approval
- [ ] Smoke test runs after each deployment

## Operations

- [ ] OpenTelemetry to Application Insights; logs structured and correlated
- [ ] Alerts: availability and error rate, routed to the team's action group
- [ ] Dashboard (requests, failures, dependencies, latency percentiles)
- [ ] Runbook stub: restart, scale, roll back, rotate credentials
- [ ] Cost: budget alert on the resource groups
