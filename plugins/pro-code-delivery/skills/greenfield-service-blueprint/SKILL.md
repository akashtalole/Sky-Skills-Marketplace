---
name: greenfield-service-blueprint
description: Take a new service from idea to a production-ready skeleton on Azure in days - clarify requirements and quality attributes, pick the hosting model (Container Apps, App Service, Functions, AKS) with reasons, lay out the repository, wire CI/CD with OIDC, managed identity, Key Vault, OpenTelemetry to Application Insights, health checks, tests and infrastructure as code, and record the first ADRs. Use when starting a new API, worker, event-driven service or web app, or when a team asks "how should we build this on Azure".
license: Apache-2.0
metadata:
  owner: Developer Platform
  version: "1.0"
---

# Greenfield service blueprint

The goal is a **walking skeleton**: the smallest end-to-end slice that is deployed to dev and
prod through the real pipeline, observable and secure, before features are added. Everything
after that is iteration.

## 1. Clarify (ask, do not assume)

Ask once, briefly, for anything not given:

- Purpose and the first user-visible slice; who calls it (users, services, events).
- **Quality attributes with numbers:** availability target (99.9%?), latency (p95), throughput,
  data residency, recovery point and time objectives, expected growth.
- Data: what is stored, classification, retention, consistency needs.
- Constraints: language and framework standards, landing zone (corp/online), network (private
  only?), existing shared services (API Management, Service Bus, identity provider).

## 2. Choose the hosting model

| Option | Choose when | Avoid when |
|:--|:--|:--|
| **Azure Container Apps** (default for services) | HTTP APIs, workers, event-driven scale (KEDA), microservices without cluster ops; Dapr if wanted | Need for Kubernetes API, custom operators, node-level control |
| **App Service** | A web app or API with simple scaling, deployment slots, built-in auth, teams new to containers | Event-driven scale to zero, many small services |
| **Azure Functions** (Flex Consumption) | Event handlers, schedules, glue; bursty load; scale to zero | Long-running or chatty request processing, heavy CPU |
| **AKS** | Platform team runs it already; need Kubernetes ecosystem, multi-tenant clusters, custom networking | A single team without Kubernetes operating capacity |

Data: Azure SQL or PostgreSQL Flexible Server for relational; Cosmos DB for global or
high-scale key/document access; Storage for blobs; Service Bus for commands, Event Grid for
events, Event Hubs for streams. Record the choice and alternatives as **ADR-0001** and
**ADR-0002** (`architecture-docs:adr`).

The vendored `azure:azure-prepare` skill can generate the Azure-ready project files and
infrastructure for the chosen services; `azure:azure-validate` checks them before deploying.

## 3. Repository layout

```text
src/<Service>/                 # application; one deployable per folder
tests/<Service>.UnitTests/
tests/<Service>.IntegrationTests/   # containers via Testcontainers or emulators
infra/                         # Terraform (terraform-platform standards) or Bicep
  envs/dev.tfvars  envs/prod.tfvars
.github/workflows/ or pipelines/    # extends the central template
docs/adr/  docs/threat-model.md
README.md  CONTRIBUTING.md  CODEOWNERS
```

See [templates/service-checklist.md](templates/service-checklist.md) for the definition of done
of the skeleton.

## 4. Built in from day one

- **Identity:** managed identity for every Azure call (`DefaultAzureCredential` or
  `ManagedIdentityCredential` in production); no connection strings with keys. Data-plane RBAC
  roles granted in IaC.
- **Secrets and config:** Key Vault references and App Configuration; nothing secret in repo or
  pipeline variables.
- **Observability:** OpenTelemetry (Azure Monitor distro) for traces, metrics and logs to
  Application Insights; correlation across calls; structured logs; a dashboard and two alerts
  (availability, error rate) defined in IaC.
- **Health:** liveness and readiness endpoints; graceful shutdown.
- **Resilience:** timeouts, retries with jitter for transient faults, circuit breaker on
  downstream calls, idempotent handlers for messages.
- **Security:** threat model (`security-engineering:threat-model-stride`), input validation,
  authN/authZ on every endpoint, dependency and code scanning in the pipeline.
- **API:** OpenAPI contract first, versioned (`architecture-docs:api-design-review`).
- **Tests:** unit + integration in CI; a smoke test after each deployment.

Use the vendored `azure-sdk-<language>` skills for correct SDK usage and the `dotnet-*` skills for
.NET specifics.

## 5. Pipeline and environments

Use the platform pipelines, do not write your own deployment logic:
Azure DevOps → extend `azure-devops-platform:ado-pipeline-templates`; GitHub → reusable workflows
with OIDC (`terraform-platform:terraform-github-pipeline` for the infrastructure part). Dev deploys
on merge; prod after approval. The landing zone comes from subscription vending
(`terraform-platform:azure-landing-zone`).

## 6. First week plan

Day 1–2: ADRs, repo, skeleton endpoint, tests, pipeline to dev. Day 3: infrastructure for prod,
approvals, observability. Day 4: threat model, security review fixes. Day 5: prod deployment of
the skeleton, runbook stub, backlog for the first features (`azure-devops-platform:ado-boards-planning`).

## Review checklist

- [ ] Quality attributes written with numbers; hosting choice recorded as an ADR
- [ ] Skeleton deployed to dev and prod by the pipeline, not by hand
- [ ] Managed identity and Key Vault; no secrets anywhere in the repo or pipeline
- [ ] Traces, logs and metrics visible in Application Insights with alerts
- [ ] Threat model done; scanners green; tests run in CI
