# Azure App Platform

Create, assemble, and operate multi-tier agentic apps centered on
**ACA Sandboxes** and **AI Gateway**. Azure App Platform keeps each app in an
isolated Git worktree and shows its components on an evidence-backed App Map.

## Install

In GitHub Copilot, open **Customize → Plugins** and install **Azure App
Platform** from the **awesome-copilot** marketplace. If the marketplace is
missing, add it first:

```sh
copilot plugin marketplace add github/awesome-copilot
copilot plugin install azure-app-platform@awesome-copilot
```

Reopen Copilot and start a new chat. Browser assets are included. Gallery
templates download from a pinned Git commit when you create an app and are
cached for later use. The first download needs Git and network access; no
`npm install` or build step is needed. The Empty Starter App is also included,
so it works offline. To download the templates again, ask Copilot to clear the
Azure App Platform template cache.

## Try it

Ask in chat:

> open Azure App Platform

On **Home**, choose **Create a new app**, pick a starter template, describe
the app, and review it. The canvas creates the app in a new Git worktree.

## What you can do

- **Create a new app:** start from **Sandboxes & AI Gateway**, **Sandboxes
  Minimal**, App Service Builder starters, a reference sample, or an empty app.
- **Open an app:** reopen an app worktree from **Home** or **Open**.
- **Assemble existing projects:** map source folders and compatible Azure
  resources into one `azure-app.yaml` manifest.
- **Build, Connect, Run, Observe, Deploy:** edit components, select the
  gateway, model, and sandbox, invoke the agent with documents, inspect the
  **App Map** and **Logs**, and deploy.

## Why use it

- **Isolated tool execution:** run untrusted tools and documents in ACA
  Sandboxes, separate from the agent. Configure an ACA Sandbox Group or session
  pool to execute untrusted tool work inside isolated cloud microVMs.
- **Governed shared access:** route model and tool calls through AI Gateway so
  that policy, rate limits, and credentials stay in one place.

## Delete a local app

Choose **Delete app** from an app's actions or from **App settings**. Stop the
app first. Deletion removes the local worktree and its canvas-created branch,
including uncommitted changes and untracked files. It does not remove Azure
resources, source repositories, or cloud deployments.

## Usage data

Usage telemetry is enabled by default to help improve this plugin. It sends
basic canvas and skill usage data, allowlisted model categories and, when
available, your numeric GitHub user ID to the
[usage metrics service](https://canvas-metrics-pilot-0b8944-add3hsghhddcbxe9.b01.azurefd.net/api/events).
The service stores an HMAC user key, not the numeric ID. Prompts, tool
inputs/outputs, credentials, customer names, paths and resource URLs are excluded.

You can [disable usage telemetry](https://github.com/microsoft/azure-dev-tools#disable-usage-telemetry).
Copilot's own telemetry is separate.
