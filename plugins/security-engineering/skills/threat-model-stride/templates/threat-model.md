# Threat model: <system or change>

| | |
|:--|:--|
| Version / date | 1.0 / YYYY-MM-DD |
| Authors | |
| Reviewed by (security) | |
| Next review | YYYY-MM-DD or on architecture change |
| Related ADRs | |

## Scope

In scope: …
Out of scope: …

## Assets

| ID | Asset | Classification | Why it matters |
|:--|:--|:--|:--|
| A1 | Customer payment records | Restricted (personal data) | Regulatory, fraud |
| A2 | Deploy identity for production | Restricted | Full control of the workload |

## Actors

| Actor | Trust | Authenticates with |
|:--|:--|:--|
| Customer | Untrusted | Entra External ID |
| Operator | Trusted, privileged | Entra ID + PIM |
| CI/CD pipeline | Trusted, privileged | Workload identity federation |

## Data flow diagram

```mermaid
flowchart LR
  subgraph Internet
    U[Customer browser]
  end
  subgraph Edge["Trust boundary: edge"]
    FD[Front Door + WAF]
  end
  subgraph App["Trust boundary: application VNet"]
    API[API - App Service]
    FN[Worker - Functions]
  end
  subgraph Data["Trust boundary: data"]
    SQL[(Azure SQL)]
    KV[(Key Vault)]
  end
  U -- HTTPS, OIDC token --> FD -- HTTPS --> API
  API -- TDS over private endpoint, managed identity --> SQL
  API -- managed identity --> KV
  API -- Service Bus, managed identity --> FN
```

## Threats

| ID | Element / flow | STRIDE | Threat (attacker path) | L | I | Risk | Mitigation (verifiable) | Status | Owner | Work item |
|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|
| T1 | Customer → Front Door | S | Stolen token replayed from another client | 2 | 3 | 6 | Short token lifetime, audience and issuer validation (test: invalid audience rejected) | Open | | |
| T2 | API → SQL | I | SQL reachable from internet if public access re-enabled | 1 | 3 | 3 | `public_network_access_enabled = false` + Azure Policy deny | Mitigated | | |
| T3 | Pipeline → production | E | Compromised dependency in build steals deploy token | 2 | 3 | 6 | Plan/apply identities split, environment approvals, pinned actions, no secrets on build agents | Open | | |

L = likelihood, I = impact (1 low – 3 high). Risk = L × I.

## Accepted risks

| Threat | Rationale | Risk owner | Expires |
|:--|:--|:--|:--|

## Security test cases

| Threat | Abuse case | Expected result |
|:--|:--|:--|
| T1 | Call the API with a token issued for another audience | 401 |
