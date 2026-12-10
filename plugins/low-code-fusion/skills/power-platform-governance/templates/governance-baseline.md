# Power Platform governance baseline: <tenant>

Owner: ______  Approved by (security, data protection): ______  Review date: ______

## Environments

| Environment / group | Type | Security group | Managed | DLP policy | Owner | Purpose |
|:--|:--|:--|:--|:--|:--|:--|
| Personal productivity (Default) | Default | — | No | Default-strict | Platform | Personal Microsoft 365 automation only |
| Developer environments | Developer | Maker's own | Yes | Developer | Each maker | Learning, prototypes |
| Finance – dev/test/prod | Sandbox/Production | sg-pp-finance | Yes | Finance | Finance apps lead | Finance applications |

Tenant settings: production and trial creation restricted to admins ☐  Environment routing on ☐

## Data policy matrix

| Connector | Default-strict | Developer | Finance | Notes |
|:--|:--|:--|:--|:--|
| Microsoft Dataverse | Business | Business | Business | |
| Office 365 Outlook | Business | Business | Business | |
| SharePoint | Business | Business | Business | |
| HTTP | Blocked | Non-business | Business (endpoint filter: `https://api.contoso.com/*`) | |
| SQL Server | Blocked | Blocked | Business (endpoint filter: `sql-finance.contoso.com`) | |
| Custom connectors | Blocked | Blocked | By URL pattern | Published via ALM |
| Social / consumer storage | Blocked | Blocked | Blocked | |
| *New connectors (default group)* | Blocked | Non-business | Blocked | |

## Managed Environment settings

| Setting | Value |
|:--|:--|
| Sharing limits (canvas apps, agents) | No "Everyone"; max group size ___ |
| Solution checker enforcement | Block |
| Usage insights | Weekly to ___ |
| Maker welcome content | Link to ___ |

## Copilot Studio

| Rule | Value |
|:--|:--|
| Agents require user authentication | Yes, except approved public agents |
| Allowed knowledge sources | SharePoint, Dataverse, approved websites |
| Allowed channels | Teams, Microsoft 365 Copilot, approved websites |

## Exceptions

| Environment | Exception | Reason | Owner | Expires |
|:--|:--|:--|:--|:--|
