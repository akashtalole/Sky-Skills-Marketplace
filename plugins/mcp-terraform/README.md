# Terraform MCP Server

Connects the agent to the official [HashiCorp Terraform MCP Server](https://github.com/hashicorp/terraform-mcp-server)
(Docker image `hashicorp/terraform-mcp-server`, pinned to **1.4.1**). With the default `registry` toolset the agent
looks up current provider resource documentation, provider and module versions, Azure Verified Modules inputs and
outputs, and Sentinel policies on the public Terraform Registry, instead of relying on what it remembers.

## Install

```bash
/plugin install mcp-terraform@sky-skills          # Claude Code (after: /plugin marketplace add akashtalole/Sky-Skills-Marketplace)
copilot plugin install mcp-terraform@sky-skills   # GitHub Copilot CLI
```

## Requirements

- Docker (Docker Desktop, Rancher Desktop or Podman with the `docker` alias) and access to Docker Hub or your
  internal mirror of the image.
- Nothing else for the public registry. For HCP Terraform or Terraform Enterprise, export a token before starting the
  agent (the container receives it through `-e TFE_TOKEN`):

```bash
export TFE_TOKEN=<team or user API token>
export TFE_ADDRESS=https://app.terraform.io   # or your Terraform Enterprise URL
```

## What is configured

| Server | Transport | Command |
| --- | --- | --- |
| `terraform` | stdio | `docker run -i --rm -e TFE_TOKEN -e TFE_ADDRESS hashicorp/terraform-mcp-server:1.4.1` |

## Change the defaults

- **Private registry and workspaces**: append `--toolsets=registry,registry-private,terraform` after the image name.
  Workspace tools that change state stay disabled unless `ENABLE_TF_OPERATIONS=true` is passed to the container;
  leave it off for shared or production organizations.
- **Internal registry mirror**: replace the image reference with your mirror and keep the pinned tag.

## Skills

| Skill | Use it for |
| --- | --- |
| `terraform-mcp-research` | Looking up exact resource arguments, provider and module versions before writing or reviewing Terraform. |

Pairs with the `terraform-platform` plugin, whose standards and templates it keeps current.
