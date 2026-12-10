---
name: adr
description: Write an Architecture Decision Record (ADR) that captures context, options considered, the decision and its consequences, using the enterprise MADR-based template. Use when choosing between technologies or designs, documenting an architectural decision, or superseding an earlier ADR.
---

# Architecture Decision Record

An ADR records one significant decision so that future engineers understand
*why*, not just *what*. Keep it short: one or two pages.

## When an ADR is warranted

Write one when a decision is hard to reverse, affects more than one team, or
changes a platform standard. Examples include choosing a datastore or messaging
system, adopting a framework, defining service boundaries, or picking an
authentication approach. Routine implementation choices don't need one.

## Procedure

1. **Find the ADR directory.** Look for `docs/adr/`, `docs/decisions/` or `adr/`. If
   none exists, use `docs/adr/` and tell the user.
2. **Number it.** Use the next free number, zero-padded to four digits:
   `0007-use-postgres-for-order-service.md`. Use a short, decision-oriented
   kebab-case slug.
3. **Gather context.** Ask for anything you can't infer: the problem and its forces,
   constraints (budget, compliance, skills, timeline) and the options under
   consideration. Read existing ADRs so you don't contradict or duplicate them.
4. **Evaluate at least two real options**, including "do nothing" where it's viable.
   Weigh each against the same decision drivers.
5. **Write it** using [template.md](template.md). Use the status `Proposed` unless the
   user says the decision is already accepted.
6. **Supersede, don't edit.** If this replaces an earlier ADR, set the old one's status
   to `Superseded by ADR-NNNN` and link both ways. Never rewrite an accepted ADR's
   decision.

## Quality bar

- The decision is one clear sentence starting with "We will…".
- Each option lists real pros *and* cons. A one-sided comparison signals a
  decision that was already made.
- Consequences include the negative ones and any follow-up work they create.
- Enterprise standards are cited where they apply: approved technology radar,
  security baseline and data classification.
