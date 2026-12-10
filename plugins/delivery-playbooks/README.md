# Delivery Playbooks

Engagement-level playbooks for architects and delivery leads. Each one runs a sequence of other
skills (first-party and vendored) with clear inputs, outputs and decision points, so a team gets
from a standing start to a governed, running system quickly:

| Skill | Use it to |
|:--|:--|
| `greenfield-kickoff` | Go from an idea to the first production release in about two weeks: decisions, landing zone, repositories, pipelines, backlog, walking skeleton |
| `brownfield-onboarding` | Take over an existing application or estate: discover, assess, stabilise, put under IaC and pipelines, then plan modernization |
| `well-architected-review` | Review a workload against the five Azure Well-Architected pillars with evidence and turn the findings into a backlog |

Every playbook shows its plan first and asks before it creates repositories, cloud resources or
work items.

## Install

```bash
/plugin install delivery-playbooks@sky-skills          # Claude Code (after: /plugin marketplace add akashtalole/Sky-Skills-Marketplace)
copilot plugin install delivery-playbooks@sky-skills   # GitHub Copilot CLI
```

