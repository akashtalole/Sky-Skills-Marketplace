---
name: incident-postmortem
description: Draft a blameless incident postmortem from notes, chat logs, timelines or alerts, using the enterprise postmortem template. Use after a production incident or outage, or when asked to write an RCA, incident review or postmortem.
---

# Incident postmortem

Turn raw incident material into a blameless postmortem that a reader who wasn't
there can follow, and that produces action items that actually get done.

## Inputs to gather

Ask for, or locate, as many of these as exist:

- Incident ticket ID, severity, and start, detection and resolution times (with time zone)
- Chat or bridge transcript, alert payloads, dashboards or graphs
- Deploys, config changes or feature-flag flips near the start time
- Customer impact: who was affected, how many, for how long, and any SLA or SLO breach

If key facts are missing, write `TBD` and list them under **Open questions**.
Never invent timestamps, numbers or causes.

## Blameless writing rules

- Describe what systems and processes allowed the failure, not who made a mistake.
  Write "the deploy pipeline allowed an unreviewed config change", not "Alex pushed
  a bad config".
- Refer to roles ("the on-call engineer"), not names.
- Ask "why" repeatedly until you reach a contributing factor the organization can
  change. There is usually more than one.
- Separate the **trigger** (what started it) from the **root and contributing
  causes** (why it was possible and why it wasn't caught sooner).

## Procedure

1. Build a timeline in UTC from the inputs. Mark detection, escalation,
   mitigation and resolution.
2. Compute the key durations: time to detect, time to mitigate and time to resolve.
3. Write the analysis using the template in [template.md](template.md).
4. Draft action items. Each one must be specific, have an owner role and a
   priority, and map to a contributing factor. Prefer actions that prevent a whole
   class of problem over one-off fixes.
5. Finish with **Open questions** for anything you couldn't confirm.

Save the result as `postmortems/YYYY-MM-DD-<short-slug>.md` unless the user names
another location.
