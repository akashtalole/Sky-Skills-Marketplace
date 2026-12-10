---
name: code-review
description: Review a diff, branch or pull request against the enterprise code review standard, covering correctness, security, performance, tests and maintainability. Use when asked to review code, check a PR before merge, or give feedback on a change.
---

# Code review

Review the change the way a senior engineer on the owning team would. Find real
problems, rank them by impact and suggest concrete fixes. Don't comment on
formatting a linter would catch.

## 1. Establish scope

1. Work out what is under review:
   - If the user named a PR, branch, commit range or files, use that.
   - Otherwise review the working tree. Run `git diff --staged` and `git diff`, and
     if both are empty run `git diff origin/HEAD...HEAD`.
2. Read the PR description, linked ticket or commit messages to learn the intent.
   If the intent isn't clear, say so in the review and don't guess.
3. Open the surrounding code, not just the diff hunks. You need callers, tests and
   configuration to judge a change.

## 2. Review checklist

Work through each area. Skip an area only when it plainly doesn't apply.

| Area | Look for |
|---|---|
| Correctness | Logic errors, off-by-one, null/undefined handling, wrong error propagation, race conditions, broken edge cases (empty, max size, unicode, time zones) |
| Security | Injection (SQL, shell, template), missing authz checks, secrets in code or logs, unsafe deserialization, SSRF, path traversal, weak crypto. Use the `secure-coding` skill for a deeper pass |
| Data & privacy | PII written to logs or analytics, missing data classification, retention or deletion gaps |
| Reliability | Missing timeouts and retries with backoff, unbounded queues or memory, non-idempotent retries, resource leaks |
| Performance | N+1 queries, work inside hot loops, missing pagination or indexes, needless allocations on hot paths |
| API & compatibility | Breaking changes to public APIs, schemas, events or config without versioning or a migration path |
| Tests | New behaviour has tests, tests assert outcomes rather than implementation, failure paths are covered, no flaky sleeps |
| Observability | Errors logged with context, metrics and traces on new critical paths, no noisy logs |
| Maintainability | Clear names, functions with one job, no dead code, comments that explain *why* |
| Operability | Feature flags for risky changes, documented migrations and a rollback plan |

## 3. Classify findings

Give every finding one severity:

- **Blocker**: will cause a bug, outage, security issue or data loss. Must fix before merge.
- **Major**: likely to cause problems or significantly hurts maintainability. Should fix before merge.
- **Minor**: an improvement worth making, now or in a follow-up.
- **Nit**: optional polish. Keep these few.

Only report what you can justify from the code. If you suspect a problem but can't
confirm it, mark it **Question** and say what would confirm it.

## 4. Output format

```markdown
## Review summary
<2–3 sentences: what the change does, overall risk (Low/Medium/High), merge recommendation>

## Findings
### [Blocker] <short title>
`path/to/file.ext:42`
<What is wrong and the concrete failure scenario>
**Suggested fix:** <code or precise description>

### [Major] ...

## What's good
- <1–3 specific things done well>

## Test gaps
- <missing scenarios, if any>
```

Order findings by severity. Cite `file:line` for every finding. If there are no
blockers or majors, say so plainly.
