---
name: api-design-review
description: Review a REST or HTTP API design (OpenAPI spec, controller code or proposal) against enterprise API guidelines for naming, versioning, errors, pagination, security and compatibility. Use when designing a new API, reviewing an OpenAPI file, or checking whether an API change is breaking.
---

# API design review

Review the API from the consumer's point of view: is it predictable, consistent
with other enterprise APIs, secure, and safe to evolve?

## Procedure

1. Locate the contract. Prefer an OpenAPI file (`openapi.yaml`, `*.openapi.json`). If
   there isn't one, derive the surface from route or controller code and note that
   a spec is missing.
2. If reviewing a change, compare against the base branch and classify each change
   as **breaking** or **non-breaking** (see below).
3. Check every guideline below and report violations with the path or operation
   they affect.

## Guidelines

**Resources and naming**
- Plural nouns for collections (`/orders`, `/orders/{orderId}`). No verbs in paths,
  except for documented custom actions (`POST /orders/{id}:cancel`).
- kebab-case path segments, camelCase JSON fields, consistent across the API.
- Nest at most two levels deep (`/customers/{id}/orders`).

**Methods and status codes**
- `GET` is safe, `PUT` and `DELETE` are idempotent, and `POST` creates resources or
  runs actions.
- Return `201` with a `Location` header on create, `204` for empty success, `404`
  vs `403` chosen deliberately (don't leak existence), `409` for conflicts and
  `429` with `Retry-After` for rate limits.
- Support `Idempotency-Key` on `POST` endpoints that create payments or orders.

**Errors**
- Use RFC 9457 Problem Details (`application/problem+json`) with `type`, `title`,
  `status`, `detail` and `instance`, plus field-level `errors` for validation.
- No stack traces, SQL or internal hostnames in error bodies.

**Collections**
- Cursor-based pagination (`?limit=&cursor=`) that returns `nextCursor`. Set a
  default and a maximum `limit`.
- Filtering and sorting use documented, allow-listed parameters.

**Versioning and compatibility**
- Put the major version in the path (`/v1/`). Don't put minor versions in URLs.
- **Breaking:** removing or renaming fields, endpoints or enum values, changing
  types, making optional inputs required, tightening validation, or changing
  default behaviour.
- **Non-breaking:** adding optional fields, endpoints or optional parameters.
  Consumers must ignore unknown fields.
- Deprecate with the `Deprecation` and `Sunset` headers and notice periods before
  removal.

**Security**
- Every operation declares a security scheme (OAuth 2.0 / OIDC scopes). Scopes are
  least-privilege and resource-oriented (`orders.read`).
- No sensitive data in query strings: tokens and PII appear in logs.
- Request size limits and input validation (formats, max lengths, enums) are in
  the schema.

**Data formats**
- Timestamps in RFC 3339 UTC, money as a decimal string plus an ISO 4217 currency,
  IDs as opaque strings.

## Output format

```markdown
## API review: <API name / spec path>
**Breaking changes:** <n> · **Guideline violations:** <n>

### Breaking changes
- `DELETE field Order.legacyStatus` in `GET /v1/orders/{id}`: <impact and migration>

### Guideline violations
| Severity | Location | Issue | Recommendation |
|---|---|---|---|
| Major | `POST /v1/createOrder` | Verb in path | `POST /v1/orders` |

### Looks good
- <conventions followed correctly>
```
