---
name: commit-messages
description: Write commit messages and pull request descriptions that follow the Conventional Commits standard used across the enterprise. Use when committing changes, writing or fixing a commit message, squashing commits, or drafting a PR title and description.
---

# Commit messages and PR descriptions

All repositories follow [Conventional Commits 1.0](https://www.conventionalcommits.org/).
Release tooling and changelogs depend on it, so get the type and scope right.

## Commit message format

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Type

| Type | Use for |
|---|---|
| `feat` | A new user-facing capability |
| `fix` | A bug fix |
| `perf` | A performance improvement with no behaviour change |
| `refactor` | A code change that neither fixes a bug nor adds a feature |
| `docs` | Documentation only |
| `test` | Adding or fixing tests only |
| `build` | Build system, dependencies, packaging |
| `ci` | CI/CD pipeline configuration |
| `chore` | Maintenance that doesn't touch src or tests |
| `revert` | Reverts an earlier commit |

### Rules

1. **Subject**: imperative mood ("add", not "added"), no trailing period, 72 characters
   or fewer including the prefix, lower-case after the colon.
2. **Scope**: the module, package or service affected (`auth`, `billing-api`). Leave it
   out when the change is repo-wide.
3. **Body**: explain *what* changed and *why*, not how. Wrap at 72 characters. Leave it
   out for trivial changes.
4. **Breaking changes**: add `!` after the type or scope (`feat(api)!: ...`) **and** a
   `BREAKING CHANGE: <description and migration path>` footer.
5. **Footers**: reference work items as `Refs: PROJ-123` or `Closes: #456`.
6. One logical change per commit. If the subject needs "and", consider splitting it.
7. Never include secrets, customer data or internal hostnames.

## Procedure

1. Run `git diff --staged` (or `git diff` if nothing is staged) and read the change.
2. Pick the type that describes the user-visible effect. When a change both fixes and
   refactors, use `fix`.
3. Infer the scope from the paths touched.
4. Draft the message and check it against every rule above.
5. If the change mixes unrelated concerns, suggest how to split it before committing.

## Examples

```
feat(checkout): support saved payment methods

Customers can now pick a stored card at checkout instead of
re-entering details. Cards are tokenised through the payments
service; no PAN data touches this service.

Refs: PAY-482
```

```
fix(auth)!: reject tokens without an audience claim

Tokens issued before the IdP migration lack `aud` and were
accepted by default.

BREAKING CHANGE: clients must request tokens with the
`api://orders` audience. See docs/auth-migration.md.
```

## Pull request descriptions

Use the PR title as the squash-commit subject (same Conventional Commits format) and
structure the body like this:

```markdown
## Summary
<What and why, in 1–3 sentences>

## Changes
- <bullet per notable change>

## Testing
- <how this was verified: unit, integration, manual steps>

## Risk & rollback
<blast radius, feature flag, migration notes, how to roll back>

Refs: PROJ-123
```
