---
name: release-notes
description: Generate release notes and changelog entries from git history between two tags or commits, grouped by Conventional Commit type and written for the intended audience. Use when preparing a release, updating CHANGELOG.md, or summarizing what changed between versions.
---

# Release notes

Produce accurate release notes from the repository's history. Every line must trace
back to a real commit or PR. Don't pad the notes or invent features.

## 1. Determine the range

1. If the user gave a range (`v1.4.0..v1.5.0`), use it.
2. Otherwise find the latest tag with `git describe --tags --abbrev=0` and use
   `<latest-tag>..HEAD`.
3. Decide the next version from the commits using SemVer:
   - any `!` or `BREAKING CHANGE` → **major**
   - any `feat` → **minor**
   - otherwise → **patch**

   (While the version is below `1.0.0`, breaking changes bump the minor version.)

## 2. Collect changes

```bash
git log --no-merges --pretty=format:'%H%x09%s%x09%an' <range>
```

For squash-merged repositories, PR numbers usually appear in the subject as `(#123)`.
Keep them, because they become links.

Group commits by type:

| Section | Types |
|---|---|
| ⚠️ Breaking changes | any commit with `!` or a `BREAKING CHANGE` footer (also list it under its own section) |
| ✨ Features | `feat` |
| 🐛 Bug fixes | `fix` |
| ⚡ Performance | `perf` |
| 🔒 Security | fixes that mention CVEs, vulnerabilities or security |
| 📚 Documentation | `docs` (only if user-facing) |
| 🧰 Maintenance | `refactor`, `build`, `ci`, `chore`, `test`. Collapse these into one line unless the user asks for detail |

Commits that don't follow Conventional Commits: read the diff summary
(`git show --stat <sha>`) and classify them. If you can't tell, put them under
**Other changes**.

## 3. Write for the audience

Ask who the notes are for if it isn't obvious:

- **Customers and end users:** describe benefits in plain language, leave out internal
  refactors, and explain every breaking change with migration steps.
- **Engineers (CHANGELOG.md):** keep scopes and PR links, and be concise.

Rewrite commit subjects into clear sentences. Don't paste them verbatim.

## 4. Output

```markdown
## [1.5.0] - 2026-03-14

### ⚠️ Breaking changes
- **api:** Orders endpoint now requires the `orders.read` scope. Request it from
  your IdP app registration before upgrading. (#412)

### ✨ Features
- **checkout:** Pay with saved cards. (#398)

### 🐛 Bug fixes
- **auth:** Sessions no longer expire early for users in UTC+13. (#405)

### 🧰 Maintenance
- Dependency updates and CI improvements (7 commits).
```

When updating `CHANGELOG.md`, insert the new section under the `## [Unreleased]`
heading (or at the top) and follow the format already in the file.
