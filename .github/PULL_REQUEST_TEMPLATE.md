## Summary

<!-- What does this add or change, and why? -->

## Type of change

- [ ] New skill in an existing plugin
- [ ] New plugin
- [ ] Improvement or fix to an existing skill
- [ ] Marketplace tooling, site or docs

## Checklist

- [ ] `make validate` passes locally
- [ ] Each skill's `name` matches its folder and its `description` says **what** it does and **when** to use it
- [ ] I bumped `version` in each changed plugin's `.claude-plugin/plugin.json` (major / minor / patch)
- [ ] I tested the skill in Claude Code (`claude --plugin-dir ./plugins/<plugin>`) and/or GitHub Copilot
- [ ] No secrets, customer data or internal hostnames
- [ ] No hooks, MCP servers, executables or broad `allowed-tools` (or a security review is linked)

## Testing notes

<!-- Prompts you tried, and what the agent did. -->
