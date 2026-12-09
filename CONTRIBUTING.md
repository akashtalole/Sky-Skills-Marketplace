# Contributing a skill

Thanks for sharing what your team knows. The full guide, with authoring guidelines and
examples, is on the catalog site:
**[Publish a skill](https://akashtalole.github.io/Sky-Skills-Marketplace/contributing/)**.

## The short version

1. **Set up**

   ```bash
   pip install -r scripts/requirements.txt
   ```

2. **Scaffold** a skill in an existing plugin, or a plugin for your team first:

   ```bash
   python3 scripts/catalog.py new-skill <plugin> <skill-name> --description "What it does. Use when ..."
   python3 scripts/catalog.py new-plugin <plugin> --description "..." --category "..." --owner "Your Team"
   ```

3. **Write** `plugins/<plugin>/skills/<skill-name>/SKILL.md`:
   - `name` matches the folder: lowercase, digits and hyphens, at most 64 characters, unique across the marketplace.
   - `description` (at most 1024 characters) says **what** the skill does and **when** to use it.
   - Keep the file under 500 lines. Put templates and long references in files next to it, linked relatively.
   - Never include secrets, customer data or internal hostnames.

4. **Test** with a real agent:

   ```bash
   claude --plugin-dir ./plugins/<plugin>          # Claude Code
   copilot plugin install ./plugins/<plugin>       # GitHub Copilot CLI
   ```

5. **Bump the version** in `plugins/<plugin>/.claude-plugin/plugin.json`: minor for a new skill, patch for a
   fix, major for breaking changes. Agents only download updates when the version changes, and CI enforces this.

6. **Validate** and open a pull request:

   ```bash
   make validate
   ```

The plugin's owning team reviews through [CODEOWNERS](.github/CODEOWNERS). When the pull request merges, the
catalog site updates automatically.
