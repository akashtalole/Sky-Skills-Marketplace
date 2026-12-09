---
name: secure-coding
description: Perform a focused security review of code or a design using OWASP Top 10 and enterprise secure coding rules, and propose fixes. Use when asked for a security review, threat check, or "is this code safe", or when touching authentication, authorization, input handling, secrets, cryptography or file and network access.
---

# Secure coding review

Find exploitable weaknesses and explain each one with a concrete attack scenario
and a fix. Favour precision over volume: one confirmed injection beats ten
theoretical warnings.

## Procedure

1. **Map the attack surface.** Identify entry points in scope: HTTP handlers, message
   consumers, CLI arguments, file parsers, scheduled jobs. Note which accept
   untrusted input and which trust boundary each one crosses.
2. **Trace untrusted data.** Follow each input to its sinks: database queries, shell
   commands, file paths, templates, HTML output, deserializers, outbound URLs and
   log statements.
3. **Check controls.** Use the checklist in
   [references/checklist.md](references/checklist.md). Load it now if you haven't.
4. **Check dependencies.** If a lockfile changed, flag new or upgraded packages and
   run the ecosystem's audit tool if available (`npm audit`, `pip-audit`,
   `mvn dependency-check:check`, `dotnet list package --vulnerable`).
5. **Check for secrets.** Search the diff for keys, tokens, passwords and connection
   strings. Any real secret is a **Critical** finding even if it was later
   removed, because it stays in git history and must be rotated.
6. **Report** using the format below.

## Severity

| Severity | Meaning |
|---|---|
| Critical | Remotely exploitable without authentication, or leaks secrets or regulated data |
| High | Exploitable by an authenticated user, or a privilege escalation |
| Medium | Needs unusual conditions, or defence-in-depth is missing on a sensitive path |
| Low | Hardening opportunity with little direct risk |

## Output format

````markdown
## Security review: <scope>
**Overall risk:** <Critical/High/Medium/Low> · **Findings:** <n>

### [High] SQL injection in order search
`src/orders/search.py:57` · CWE-89 · OWASP A03:2021
**Attack:** `GET /orders?sort=id;DROP TABLE orders--` is interpolated into ORDER BY.
**Fix:** Allow-list sortable columns; never interpolate identifiers.
```python
SORTABLE = {"id", "created_at", "total"}
if sort not in SORTABLE:
    raise BadRequest("invalid sort")
```

### Controls verified
- <what you checked and found correct, so reviewers know it was covered>
````

## Rules

- Never print or repeat secret values you find. Reference them by file and line only.
- Don't run exploits against shared or production environments. Reason from code,
  or use local tests.
- If the fix needs a platform control (WAF rule, IAM policy, secret rotation), say
  which team owns it.
