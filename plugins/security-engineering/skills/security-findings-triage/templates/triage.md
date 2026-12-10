# Security triage: <scope> — <date>

## Summary

| Priority | Open | New since last triage | SLA breached |
|:--|--:|--:|--:|
| P1 | | | |
| P2 | | | |
| P3 | | | |
| P4 | | | |

Top systemic causes and proposed guardrails:

1. …

## Findings

| ID | Priority | Root cause | Locations | Sources | Exploitability / exposure | Owner | Decision | Due | Work item |
|:--|:--|:--|--:|:--|:--|:--|:--|:--|:--|
| F-001 | P1 | Storage account key in `appsettings.json` history (valid) | 1 | GHAS secret scanning #12 | Valid key, account reachable from internet | payments-api | Fix: rotate key, disable shared key auth | YYYY-MM-DD | |
| F-002 | P2 | `Newtonsoft.Json` < 13.0.1 (CVE-…) | 12 repos | Dependabot, ADO dependency scanning | Reachable deserialisation, internal only | platform-libs | Fix: bump in shared package | YYYY-MM-DD | |
| F-003 | P3 | Module `storage` leaves `public_network_access` default | 40 accounts | Checkov, Defender for Cloud | Firewall rules present on 38 | platform | Fix in module + Azure Policy deny | YYYY-MM-DD | |

## Accepted risks and false positives

| ID | Decision | Evidence / rationale | Risk owner | Expires |
|:--|:--|:--|:--|:--|
