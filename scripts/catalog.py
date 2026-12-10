#!/usr/bin/env python3
"""Validate the Sky Skills marketplace and generate the GitHub Pages catalog.

The repository has one source of truth:

    .claude-plugin/marketplace.json          curated list of plugins (Claude Code + Copilot CLI)
    plugins/<plugin>/.claude-plugin/plugin.json
    plugins/<plugin>/skills/<skill>/SKILL.md
    plugins/<plugin>/.upstream.json          present only in plugins vendored by sync_upstream.py
    catalog.yml                              categories and personas

First-party plugins are held to the full policy. Vendored plugins (with
.upstream.json) are checked for what the marketplace needs (manifest, at least one
skill, a name and description per skill); anything else is reported as a notice,
because the fix belongs upstream.

Subcommands:

    validate                 check manifests and skills against the marketplace policy
    build-site               validate, then write docs/_data/catalog.json and docs/catalog/<plugin>/ pages
    new-plugin NAME          scaffold a plugin and register it in marketplace.json
    new-skill PLUGIN NAME    scaffold a skill inside an existing plugin
    check-versions           fail if a plugin changed since --base without a version bump

Run `python3 scripts/catalog.py <subcommand> --help` for options.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover - guidance for first-time contributors
    sys.exit("PyYAML is required: pip install -r scripts/requirements.txt")

ROOT = Path(__file__).resolve().parent.parent
MARKETPLACE_FILE = ROOT / ".claude-plugin" / "marketplace.json"
PLUGINS_DIR = ROOT / "plugins"
DOCS_DIR = ROOT / "docs"
DATA_FILE = DOCS_DIR / "_data" / "catalog.json"
CATALOG_DIR = DOCS_DIR / "catalog"
SKILL_TEMPLATE = ROOT / "templates" / "skill" / "SKILL.md"
TAXONOMY_FILE = ROOT / "catalog.yml"
UPSTREAM_FILE = ROOT / "upstream" / "sources.yaml"
PERSONAS_DIR = DOCS_DIR / "personas"
SCENARIOS_FILE = ROOT / "scenarios.yml"
SCENARIOS_DIR = DOCS_DIR / "scenarios"
SDLC_FILE = ROOT / "sdlc.yml"
SCENARIO_TYPES = {
    "greenfield": ("Greenfield", "label-green"),
    "brownfield": ("Brownfield", "label-yellow"),
    "hybrid": ("Greenfield + brownfield", "label-blue"),
}
# How a scenario's solution is built: (label, icon, description).
SCENARIO_APPROACHES = {
    "low-code": ("Low-code", "🧩", "Makers build with Power Platform, Copilot Studio or ready-made skills."),
    "pro-code": ("Pro-code", "💻", "Developers write the code, infrastructure and tests."),
    "fusion": ("Fusion", "🤝", "Makers and developers build one solution together."),
}
INDEX_FILE = DOCS_DIR / "assets" / "data" / "search-index.json"
PROVENANCE_FILE = ".upstream.json"
RESERVED_PLUGIN_NAMES = {"categories"}

TIERS = {
    "first-party": ("First-party", "label-green", "Written and owned in this repository."),
    "vendor-official": ("Vendor official", "label-blue", "Published by the product vendor and vendored at a pinned commit."),
    "community": ("Community", "label-yellow", "Community collection, vendored at a pinned commit. Review before enabling org-wide."),
}
WORDS = {
    "ado": "ADO", "ai": "AI", "aks": "AKS", "api": "API", "aspnetcore": "ASP.NET Core", "devops": "DevOps",
    "dotnet": ".NET", "dotnet11": ".NET 11", "github": "GitHub", "iq": "IQ", "javascript": "JavaScript",
    "maui": "MAUI", "mcp": "MCP", "mcs": "MCS", "msbuild": "MSBuild", "msgraph": "Microsoft Graph", "nuget": "NuGet",
    "pcf": "PCF", "postgres": "PostgreSQL", "powerbi": "Power BI", "sdk": "SDK", "sharepoint": "SharePoint",
    "sre": "SRE", "typescript": "TypeScript", "winforms": "WinForms",
}


def smart_title(name: str) -> str:
    """Display name for a plugin id: azure-sdk-python -> Azure SDK Python."""
    return " ".join(WORDS.get(w, w.capitalize()) for w in name.split("-"))


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
MAX_NAME = 64
MAX_DESCRIPTION = 1024
MAX_SKILL_LINES = 500

# Frontmatter keys understood by both Claude Code and GitHub Copilot (Agent Skills spec
# plus the invocation controls both products document). Anything else still loads in
# Claude Code but may be ignored elsewhere, so it is reported as a warning.
PORTABLE_SKILL_KEYS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
    "argument-hint",
    "user-invocable",
    "disable-model-invocation",
}
REQUIRED_PLUGIN_FIELDS = ("name", "version", "description", "author", "license")
LINK_RE = re.compile(r"(!?\[[^\]]*\]\()([^)\s]+)(\))")


# --------------------------------------------------------------------------- model


@dataclass
class Skill:
    name: str
    description: str
    path: Path
    body: str
    frontmatter: dict
    files: list[str] = field(default_factory=list)


@dataclass
class Plugin:
    entry: dict
    manifest: dict
    path: Path
    skills: list[Skill] = field(default_factory=list)
    provenance: dict | None = None

    @property
    def name(self) -> str:
        return self.entry["name"]

    @property
    def display_name(self) -> str:
        return self.manifest.get("displayName") or smart_title(self.name)

    @property
    def vendored(self) -> bool:
        return self.provenance is not None

    @property
    def tier(self) -> str:
        return (self.provenance or {}).get("tier", "first-party")

    @property
    def category(self) -> str:
        return self.entry.get("category", "Other")


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.notices: list[str] = []

    def notice(self, where: Path | str, msg: str) -> None:
        self.notices.append(f"{_rel(where)}: {msg}")

    def error(self, where: Path | str, msg: str) -> None:
        self.errors.append(f"{_rel(where)}: {msg}")

    def warn(self, where: Path | str, msg: str) -> None:
        self.warnings.append(f"{_rel(where)}: {msg}")

    def print(self, verbose: bool = False) -> None:
        if verbose:
            for n in self.notices:
                print(f"  notice   {n}")
        for w in self.warnings:
            print(f"  warning  {w}")
        for e in self.errors:
            print(f"  error    {e}")


def _rel(p: Path | str) -> str:
    try:
        return str(Path(p).resolve().relative_to(ROOT))
    except ValueError:
        return str(p)


# ----------------------------------------------------------------------- loading


def load_json(path: Path, report: Report) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        report.error(path, "file not found")
        return None
    except json.JSONDecodeError as exc:
        report.error(path, f"invalid JSON: {exc}")
        return None
    if not isinstance(data, dict):
        report.error(path, "must contain a JSON object")
        return None
    return data


def split_frontmatter(text: str) -> tuple[str | None, str]:
    """Return (frontmatter, body). Frontmatter must open on the first line."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "".join(lines[1:i]), "".join(lines[i + 1 :])
    return None, text


def check_name(value, where: Path, report: Report, what: str) -> bool:
    if not isinstance(value, str) or not value:
        report.error(where, f"{what} name is missing")
        return False
    if len(value) > MAX_NAME or not NAME_RE.match(value):
        report.error(
            where,
            f"{what} name '{value}' must be lowercase letters, digits and single hyphens, "
            f"at most {MAX_NAME} characters",
        )
        return False
    return True


def check_description(value, where: Path, report: Report, what: str) -> None:
    if not isinstance(value, str) or not value.strip():
        report.error(where, f"{what} description is missing")
    elif len(value) > MAX_DESCRIPTION:
        report.error(where, f"{what} description is {len(value)} characters (max {MAX_DESCRIPTION})")


def _loose_frontmatter(raw: str) -> dict:
    """Best-effort name/description from frontmatter that is not valid YAML."""
    out: dict = {}
    lines = raw.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^(name|description):\s*(.*)$", line)
        if not m:
            continue
        value = m.group(2).strip()
        if value in ("|", ">", "|-", ">-", ""):
            block = []
            for nxt in lines[i + 1 :]:
                if nxt.strip() and not nxt.startswith((" ", "\t")):
                    break
                block.append(nxt.strip())
            value = " ".join(b for b in block if b)
        out[m.group(1)] = value.strip("'\"")
    return out


def load_skill(skill_dir: Path, report: Report, lenient: bool = False) -> Skill | None:
    """Load one skill. lenient=True (vendored plugins) downgrades policy findings to notices."""
    error = report.notice if lenient else report.error
    warn = report.notice if lenient else report.warn
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        error(skill_dir, "skill directory has no SKILL.md (the file name is case-sensitive)")
        return None
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    raw_fm, body = split_frontmatter(text)
    if raw_fm is None:
        error(skill_md, "YAML frontmatter must start on line 1 with '---' and be closed with '---'")
        if not lenient:
            return None
        raw_fm = ""
    try:
        fm = yaml.safe_load(raw_fm) or {}
    except yaml.YAMLError as exc:
        error(skill_md, f"frontmatter is not valid YAML: {str(exc).splitlines()[0]}")
        if not lenient:
            return None
        fm = _loose_frontmatter(raw_fm)
    if not isinstance(fm, dict):
        error(skill_md, "frontmatter must be a YAML mapping")
        if not lenient:
            return None
        fm = {}

    name = fm.get("name")
    if check_name(name, skill_md, report if not lenient else Report(), "skill"):
        if name != skill_dir.name:
            error(skill_md, f"skill name '{name}' must match its directory name '{skill_dir.name}'")
    elif lenient:
        report.notice(skill_md, "skill name is missing or invalid; the directory name is used")
    if lenient:
        name = skill_dir.name
        description = fm.get("description")
        if not isinstance(description, str) or not description.strip():
            report.notice(skill_md, "skill description is missing")
            description = ""
    else:
        check_description(fm.get("description"), skill_md, report, "skill")
        description = fm.get("description", "")

    if not lenient:
        extra = sorted(set(fm) - PORTABLE_SKILL_KEYS)
        if extra:
            warn(
                skill_md,
                f"frontmatter keys {extra} are Claude Code-specific and may be ignored by GitHub Copilot",
            )
        if not body.strip():
            error(skill_md, "SKILL.md has no instructions after the frontmatter")
        if len(text.splitlines()) > MAX_SKILL_LINES:
            warn(skill_md, f"SKILL.md is over {MAX_SKILL_LINES} lines; move detail into supporting files")
        if "{% endraw %}" in body:
            error(skill_md, "'{% endraw %}' cannot appear in SKILL.md (it breaks the catalog site)")
        if "Authoring checklist (delete this comment" in body:
            warn(skill_md, "remove the template's authoring checklist comment")

        # Every relative link must resolve inside the skill directory.
        for _, target, _ in LINK_RE.findall(_prose_only(body)):
            if re.match(r"^[a-z][a-z0-9+.-]*:|^#|^/", target, re.I):
                continue
            resolved = (skill_dir / target.split("#", 1)[0]).resolve()
            if not resolved.exists():
                error(skill_md, f"broken relative link '{target}'")
            elif skill_dir.resolve() not in resolved.parents and resolved != skill_dir.resolve():
                error(skill_md, f"link '{target}' points outside the skill directory")

    files = []
    if not lenient:
        files = sorted(
            str(p.relative_to(skill_dir)).replace(os.sep, "/")
            for p in skill_dir.rglob("*")
            if p.is_file() and p.name != ".DS_Store"
        )
    return Skill(
        name=name if isinstance(name, str) and name else skill_dir.name,
        description=" ".join(str(description).split()),
        path=skill_dir,
        body=body,
        frontmatter=fm,
        files=files,
    )


def load_marketplace(report: Report) -> tuple[dict | None, list[Plugin]]:
    market = load_json(MARKETPLACE_FILE, report)
    if market is None:
        return None, []

    check_name(market.get("name"), MARKETPLACE_FILE, report, "marketplace")
    owner = market.get("owner")
    if not isinstance(owner, dict) or not owner.get("name"):
        report.error(MARKETPLACE_FILE, "owner.name is required")
    if not (market.get("description") or (market.get("metadata") or {}).get("description")):
        report.warn(MARKETPLACE_FILE, "add metadata.description; it is shown to users")

    entries = market.get("plugins")
    if not isinstance(entries, list) or not entries:
        report.error(MARKETPLACE_FILE, "plugins must be a non-empty array")
        return market, []

    plugins: list[Plugin] = []
    seen: set[str] = set()
    listed_dirs: set[Path] = set()
    for i, entry in enumerate(entries):
        where = f"{_rel(MARKETPLACE_FILE)} plugins[{i}]"
        if not isinstance(entry, dict):
            report.error(where, "entry must be an object")
            continue
        name = entry.get("name")
        if not check_name(name, where, report, "plugin"):
            continue
        if name in RESERVED_PLUGIN_NAMES:
            report.error(where, f"plugin name '{name}' is reserved by the catalog site")
        if name in seen:
            report.error(where, f"duplicate plugin name '{name}'")
        seen.add(name)
        check_description(entry.get("description"), where, report, "plugin")
        if not entry.get("category"):
            report.error(where, "category is required for the catalog site")

        source = entry.get("source")
        if not isinstance(source, str):
            report.error(where, "this marketplace hosts plugins in-repo: source must be './plugins/<name>'")
            continue
        if not source.startswith("./") or ".." in Path(source).parts:
            report.error(where, f"source '{source}' must be a relative path starting with './' and without '..'")
            continue
        plugin_dir = (ROOT / source).resolve()
        if plugin_dir != (PLUGINS_DIR / name).resolve():
            report.error(where, f"source '{source}' should be './plugins/{name}'")
        if not plugin_dir.is_dir():
            report.error(where, f"source directory '{source}' does not exist")
            continue
        listed_dirs.add(plugin_dir)

        manifest_path = plugin_dir / ".claude-plugin" / "plugin.json"
        manifest = load_json(manifest_path, report)
        if manifest is None:
            continue
        for key in REQUIRED_PLUGIN_FIELDS:
            if not manifest.get(key):
                report.error(manifest_path, f"'{key}' is required")
        if manifest.get("name") and manifest["name"] != name:
            report.error(manifest_path, f"name '{manifest['name']}' must match the marketplace entry '{name}'")
        version = manifest.get("version")
        if version and not SEMVER_RE.match(str(version)):
            report.error(manifest_path, f"version '{version}' is not semantic versioning (MAJOR.MINOR.PATCH)")
        if "version" in entry:
            report.error(where, "set version only in plugin.json; plugin.json wins and the two drift apart")
        author = manifest.get("author")
        if author is not None and (not isinstance(author, dict) or not author.get("name")):
            report.error(manifest_path, "author must be an object with a name")

        provenance = None
        provenance_path = plugin_dir / PROVENANCE_FILE
        if provenance_path.is_file():
            provenance = load_json(provenance_path, report)
            if provenance is not None:
                for key in ("source", "repository", "ref", "url", "publisher", "tier", "license"):
                    if not provenance.get(key):
                        report.error(provenance_path, f"'{key}' is required")
                if provenance.get("tier") not in TIERS or provenance.get("tier") == "first-party":
                    report.error(provenance_path, f"tier must be 'vendor-official' or 'community', not {provenance.get('tier')!r}")
        plugin = Plugin(entry=entry, manifest=manifest, path=plugin_dir, provenance=provenance)
        skills_dir = plugin_dir / "skills"
        if skills_dir.is_dir():
            for skill_dir in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
                if plugin.vendored and not (skill_dir / "SKILL.md").is_file():
                    continue  # shared helper folders inside upstream skills/
                skill = load_skill(skill_dir, report, lenient=plugin.vendored)
                if skill:
                    plugin.skills.append(skill)
        if not plugin.skills:
            report.error(plugin_dir, "plugin has no skills (expected skills/<name>/SKILL.md)")
        plugins.append(plugin)

    if PLUGINS_DIR.is_dir():
        for d in sorted(p for p in PLUGINS_DIR.iterdir() if p.is_dir()):
            if d.resolve() not in listed_dirs:
                report.error(d, "plugin directory is not listed in .claude-plugin/marketplace.json")

    # First-party skill names must be unique: the install script copies skills into one
    # flat directory (~/.copilot/skills, .github/skills). Vendored plugins may repeat a
    # name; agents namespace skills by plugin and the install script keeps the first.
    owners: dict[str, str] = {}
    for plugin in plugins:
        if plugin.vendored:
            continue
        for skill in plugin.skills:
            if skill.name in owners:
                report.error(
                    skill.path,
                    f"skill name '{skill.name}' is already used by plugin '{owners[skill.name]}'",
                )
            owners.setdefault(skill.name, plugin.name)

    titles: dict[str, str] = {}
    for plugin in plugins:
        title = plugin.display_name.lower()
        if title in titles:
            report.error(plugin.path, f"display name '{plugin.display_name}' is also used by '{titles[title]}'; set displayName")
        titles[title] = plugin.name

    return market, plugins


def load_taxonomy(plugins: list[Plugin], report: Report) -> dict:
    """Read catalog.yml and check every category, plugin and skill it names."""
    try:
        data = yaml.safe_load(TAXONOMY_FILE.read_text(encoding="utf-8")) or {}
    except FileNotFoundError:
        report.error(TAXONOMY_FILE, "file not found")
        return {"categories": [], "personas": []}
    except yaml.YAMLError as exc:
        report.error(TAXONOMY_FILE, f"invalid YAML: {exc}")
        return {"categories": [], "personas": []}

    categories = data.get("categories") or []
    names = [c.get("name") for c in categories]
    for dup in sorted({n for n in names if names.count(n) > 1}):
        report.error(TAXONOMY_FILE, f"category '{dup}' is listed twice")
    by_plugin = {p.name: p for p in plugins}
    for plugin in plugins:
        if plugin.category not in names:
            report.error(plugin.path, f"category '{plugin.category}' is not defined in catalog.yml")
    titles = {p.display_name.lower(): p.name for p in plugins}
    for c in categories:
        if not c.get("description"):
            report.error(TAXONOMY_FILE, f"category '{c.get('name')}' needs a description")
        if str(c.get("name", "")).lower() in titles:
            report.error(TAXONOMY_FILE, f"category '{c['name']}' has the same title as plugin '{titles[c['name'].lower()]}'")

    personas = data.get("personas") or []
    seen: set[str] = set()
    for persona in personas:
        pid = persona.get("id")
        where = f"{_rel(TAXONOMY_FILE)} persona '{pid}'"
        if not isinstance(pid, str) or not NAME_RE.match(pid) or pid in seen:
            report.error(where, "id must be a unique lowercase-hyphenated name")
        seen.add(pid)
        for key in ("title", "summary"):
            if not persona.get(key):
                report.error(where, f"'{key}' is required")
        for key in ("plugins", "mcp"):
            for ref in persona.get(key) or []:
                if ref not in by_plugin:
                    report.error(where, f"{key}: plugin '{ref}' is not in the marketplace")
        for journey in ("greenfield", "brownfield"):
            for step in persona.get(journey) or []:
                ref = str(step.get("skill", ""))
                plugin_name, _, skill_name = ref.partition(":")
                plugin = by_plugin.get(plugin_name)
                if not step.get("title"):
                    report.error(where, f"{journey}: every step needs a title")
                if plugin is None or not any(s.name == skill_name for s in plugin.skills):
                    report.error(where, f"{journey}: skill '{ref}' does not exist (use <plugin>:<skill>)")
    return {"categories": categories, "personas": personas}


def _strings(value) -> bool:
    return isinstance(value, list) and bool(value) and all(isinstance(v, str) and v.strip() for v in value)


def load_scenarios(plugins: list[Plugin], personas: list[dict], report: Report) -> dict:
    """Read scenarios.yml and check every skill, persona, MCP plugin and scenario it names."""
    empty = {"program": [], "scenarios": []}
    if not SCENARIOS_FILE.is_file():
        return empty
    try:
        data = yaml.safe_load(SCENARIOS_FILE.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        report.error(SCENARIOS_FILE, f"invalid YAML: {exc}")
        return empty

    by_plugin = {p.name: p for p in plugins}
    persona_ids = {p.get("id") for p in personas}
    scenarios = data.get("scenarios") or []
    ids = [s.get("id") for s in scenarios]
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        report.error(SCENARIOS_FILE, f"scenario '{dup}' is listed twice")

    for sc in scenarios:
        sid = sc.get("id")
        where = f"{_rel(SCENARIOS_FILE)} scenario '{sid}'"
        if not isinstance(sid, str) or not NAME_RE.match(sid):
            report.error(where, "id must be a lowercase-hyphenated name")
        for key in ("title", "summary", "situation", "industry"):
            if not isinstance(sc.get(key), str) or not sc[key].strip():
                report.error(where, f"'{key}' is required")
        if sc.get("type") not in SCENARIO_TYPES:
            report.error(where, f"type must be one of {', '.join(SCENARIO_TYPES)}")
        if sc.get("approach") not in SCENARIO_APPROACHES:
            report.error(where, f"approach must be one of {', '.join(SCENARIO_APPROACHES)}")
        for key in ("goals", "prerequisites", "outcomes", "guardrails"):
            if not _strings(sc.get(key)):
                report.error(where, f"'{key}' must be a non-empty list of strings")
        sc_personas = sc.get("personas") or []
        if not sc_personas:
            report.error(where, "'personas' needs at least one persona id")
        for pid in sc_personas:
            if pid not in persona_ids:
                report.error(where, f"persona '{pid}' is not defined in catalog.yml")
        for ref in sc.get("mcp") or []:
            plugin = by_plugin.get(ref)
            if plugin is None:
                report.error(where, f"mcp: plugin '{ref}' is not in the marketplace")
            elif not (plugin.path / ".mcp.json").is_file():
                report.error(where, f"mcp: plugin '{ref}' has no .mcp.json")
        for ref in sc.get("related") or []:
            if ref == sid or ref not in ids:
                report.error(where, f"related: '{ref}' is not another scenario")
        phases = sc.get("phases") or []
        if not phases:
            report.error(where, "needs at least one phase")
        for n, phase in enumerate(phases, start=1):
            pwhere = f"{where} phase {n}"
            for key in ("name", "lead", "goal", "gate"):
                if not isinstance(phase.get(key), str) or not phase[key].strip():
                    report.error(pwhere, f"'{key}' is required")
            if phase.get("lead") in persona_ids and phase["lead"] not in sc_personas:
                report.error(pwhere, f"lead '{phase['lead']}' must also be listed in the scenario's personas")
            steps = phase.get("steps") or []
            if not steps:
                report.error(pwhere, "needs at least one step")
            for step in steps:
                for key in ("title", "prompt", "output"):
                    if not isinstance(step.get(key), str) or not step[key].strip():
                        report.error(pwhere, f"every step needs a '{key}'")
                ref = str(step.get("skill", ""))
                plugin_name, _, skill_name = ref.partition(":")
                plugin = by_plugin.get(plugin_name)
                if plugin is None or not any(s.name == skill_name for s in plugin.skills):
                    report.error(pwhere, f"skill '{ref}' does not exist (use <plugin>:<skill>)")
        folders: dict[str, set[str]] = {}
        for phase in phases:
            for step in phase.get("steps") or []:
                plugin_name, _, skill_name = str(step.get("skill", "")).partition(":")
                folders.setdefault(skill_name, set()).add(plugin_name)
        for skill_name, owners in sorted(folders.items()):
            if len(owners) > 1:
                report.error(
                    where,
                    f"skill folders are flat when the scenario kit is installed: '{skill_name}' comes from "
                    f"{', '.join(sorted(owners))}; use one of them",
                )
        # Scenario pages go through Liquid; template tags in the text would break the build.
        if re.search(r"\{\{|\{%", json.dumps(sc, ensure_ascii=False)):
            report.error(where, "text must not contain Liquid tags ({{ or {%)")

    # scripts/install-skills.sh reads `--approach` line by line; keep that in step with the YAML.
    layout: dict[str, str] = {}
    current = ""
    for line in SCENARIOS_FILE.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^  - id: *(\S+)", line)
        if m:
            current = m.group(1).strip("\"'")
            continue
        m = re.match(r"^    approach: *(\S+)", line)
        if m and current:
            layout[current] = m.group(1).strip("\"'")
    for sc in scenarios:
        if sc.get("approach") in SCENARIO_APPROACHES and layout.get(sc.get("id")) != sc["approach"]:
            report.error(
                f"{_rel(SCENARIOS_FILE)} scenario '{sc.get('id')}'",
                "write 'approach:' as a plain key at four spaces under '  - id:' so install-skills.sh --approach can read it",
            )

    program = data.get("program") or []
    placed: list[str] = []
    for stage in program:
        swhere = f"{_rel(SCENARIOS_FILE)} program stage '{stage.get('name')}'"
        if not stage.get("name") or not stage.get("description"):
            report.error(swhere, "'name' and 'description' are required")
        for ref in stage.get("scenarios") or []:
            if ref not in ids:
                report.error(swhere, f"scenario '{ref}' does not exist")
            placed.append(ref)
    if program:
        for sid in ids:
            if placed.count(sid) != 1:
                report.error(SCENARIOS_FILE, f"scenario '{sid}' must appear in exactly one program stage")
    return {"program": program, "scenarios": scenarios}


def sdlc_layout(text: str) -> set[tuple[str, str, str]]:
    """(stage, track, plugin:skill) triples read line by line, the way scripts/install-skills.sh reads them."""
    found: set[tuple[str, str, str]] = set()
    in_stages = in_tracks = False
    stage = track = ""
    for line in text.splitlines():
        if line.startswith("stages:"):
            in_stages = True
            continue
        if in_stages and re.match(r"^[^ #]", line):
            in_stages = False
        if not in_stages:
            continue
        m = re.match(r"^  - id: *(\S+)", line)
        if m:
            stage, track, in_tracks = m.group(1).strip("\"'"), "", False
            continue
        if re.match(r"^    tracks:", line):
            in_tracks = True
            continue
        if re.match(r"^    [a-z]", line):
            in_tracks = False
            continue
        m = re.match(r"^      ([a-z0-9-]+):\s*$", line)
        if in_tracks and m:
            track = m.group(1)
            continue
        m = re.match(r"^        - skill: *(\S+)", line)
        if in_tracks and track and m:
            found.add((stage, track, m.group(1).strip("\"'")))
    return found


def load_sdlc(plugins: list[Plugin], personas: list[dict], scenarios: list[dict], report: Report) -> dict:
    """Read sdlc.yml, check every reference in it, and check the lifecycle stage of every scenario phase."""
    empty = {"tracks": [], "stages": []}
    if not SDLC_FILE.is_file():
        return empty
    text = SDLC_FILE.read_text(encoding="utf-8")
    try:
        data = yaml.safe_load(text) or {}
    except yaml.YAMLError as exc:
        report.error(SDLC_FILE, f"invalid YAML: {exc}")
        return empty

    by_plugin = {p.name: p for p in plugins}
    persona_ids = {p.get("id") for p in personas}
    where_file = _rel(SDLC_FILE)

    tracks = data.get("tracks") or []
    track_ids = [t.get("id") for t in tracks]
    if not tracks:
        report.error(where_file, "needs at least one track")
    for t in tracks:
        where = f"{where_file} track '{t.get('id')}'"
        if not isinstance(t.get("id"), str) or not NAME_RE.match(t["id"]) or track_ids.count(t["id"]) > 1:
            report.error(where, "id must be a unique lowercase-hyphenated name")
        for key in ("name", "description"):
            if not isinstance(t.get(key), str) or not t[key].strip():
                report.error(where, f"'{key}' is required")

    stages = data.get("stages") or []
    stage_ids = [s.get("id") for s in stages]
    if not stages:
        report.error(where_file, "needs at least one stage")
    triples: set[tuple[str, str, str]] = set()
    for st in stages:
        sid = st.get("id")
        where = f"{where_file} stage '{sid}'"
        if not isinstance(sid, str) or not NAME_RE.match(sid) or stage_ids.count(sid) > 1:
            report.error(where, "id must be a unique lowercase-hyphenated name")
        for key in ("name", "question", "summary", "gate"):
            if not isinstance(st.get(key), str) or not st[key].strip():
                report.error(where, f"'{key}' is required")
        for key in ("artifacts", "checklist"):
            if not _strings(st.get(key)):
                report.error(where, f"'{key}' must be a non-empty list of strings")
        if not st.get("personas"):
            report.error(where, "'personas' needs at least one persona id")
        for pid in st.get("personas") or []:
            if pid not in persona_ids:
                report.error(where, f"persona '{pid}' is not defined in catalog.yml")
        for ref in st.get("mcp") or []:
            plugin = by_plugin.get(ref)
            if plugin is None:
                report.error(where, f"mcp: plugin '{ref}' is not in the marketplace")
            elif not (plugin.path / ".mcp.json").is_file():
                report.error(where, f"mcp: plugin '{ref}' has no .mcp.json")
        st_tracks = st.get("tracks") or {}
        if not isinstance(st_tracks, dict) or not any(st_tracks.values()):
            report.error(where, "'tracks' must map track ids to lists of skills")
            continue
        for tid, entries in st_tracks.items():
            twhere = f"{where} track '{tid}'"
            if tid not in track_ids:
                report.error(twhere, "is not a track defined at the top of the file")
            refs = []
            for entry in entries or []:
                ref = str((entry or {}).get("skill", ""))
                plugin_name, _, skill_name = ref.partition(":")
                plugin = by_plugin.get(plugin_name)
                if plugin is None or not any(s.name == skill_name for s in plugin.skills):
                    report.error(twhere, f"skill '{ref}' does not exist (use <plugin>:<skill>)")
                if not isinstance(entry.get("use"), str) or not entry["use"].strip():
                    report.error(twhere, f"skill '{ref}' needs a 'use' line")
                if ref in refs:
                    report.error(twhere, f"skill '{ref}' is listed twice")
                refs.append(ref)
                triples.add((str(sid), str(tid), ref))
    if re.search(r"\{\{|\{%", json.dumps(data, ensure_ascii=False)):
        report.error(where_file, "text must not contain Liquid tags ({{ or {%)")
    # Skill folders are flat when copied, so `install-skills.sh --stage all` can only install one skill per name.
    owners: dict[str, set[str]] = {}
    for _, _, ref in triples:
        plugin_name, _, skill_name = ref.partition(":")
        owners.setdefault(skill_name, set()).add(plugin_name)
    for skill_name, names in sorted(owners.items()):
        if len(names) > 1:
            report.error(
                where_file,
                f"skills named '{skill_name}' come from {', '.join(sorted(names))}: skill folders are flat, "
                "so install-skills.sh can install only one; map just one of them",
            )
    if triples and sdlc_layout(text) != triples:
        report.error(
            where_file,
            "layout differs from what scripts/install-skills.sh reads: keep stages as '  - id:', track keys "
            "under 'tracks:' at six spaces and entries as '        - skill: <plugin>:<skill>'",
        )

    for sc in scenarios:
        for n, phase in enumerate(sc.get("phases") or [], start=1):
            pwhere = f"{_rel(SCENARIOS_FILE)} scenario '{sc.get('id')}' phase {n}"
            stage = phase.get("stage")
            if stage is not None and stage not in stage_ids:
                report.error(pwhere, f"stage '{stage}' is not a stage in sdlc.yml")
            if stage is None and phase.get("lead") in persona_ids:
                report.error(pwhere, "needs a 'stage' from sdlc.yml (persona-led phases build the app)")
    return {"tracks": tracks, "stages": stages}


# --------------------------------------------------------------------- site output


def git_repo_slug() -> str:
    """owner/repo from GITHUB_REPOSITORY or the origin remote."""
    if os.environ.get("GITHUB_REPOSITORY"):
        return os.environ["GITHUB_REPOSITORY"]
    try:
        url = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "OWNER/REPO"
    match = re.search(r"github\.com[:/]+([^/]+/[^/]+?)(?:\.git)?/?$", url)
    if match:
        return match.group(1)
    match = re.search(r"/git/([^/]+/[^/]+?)(?:\.git)?/?$", url)  # local proxy remotes
    return match.group(1) if match else "OWNER/REPO"


def _map_prose(markdown: str, fn, code_fn=lambda line: line) -> str:
    """Apply fn to lines outside fenced code blocks and code_fn to fences and their contents."""
    out: list[str] = []
    fence: str | None = None
    for line in markdown.splitlines():
        stripped = line.lstrip()
        match = re.match(r"^(`{3,}|~{3,})", stripped)
        if match:
            marker = match.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence) and not stripped[len(marker):].strip():
                fence = None
            out.append(code_fn(line))
        else:
            out.append(code_fn(line) if fence else fn(line))
    return "\n".join(out) + "\n"


def demote_headings(markdown: str, levels: int = 1) -> str:
    """Push ATX headings down so SKILL.md content nests under the page title."""
    return _map_prose(markdown, lambda line: "#" * levels + line if re.match(r"^#{1,5} ", line) else line)


def _prose_only(markdown: str) -> str:
    """Markdown with code blocks, inline code and HTML comments removed (for link checks)."""
    text = re.sub(r"<!--.*?-->", "", markdown, flags=re.S)
    return _map_prose(text, lambda line: re.sub(r"`+[^`]*`+", "", line), code_fn=lambda line: "")


def absolutize_links(markdown: str, base_url: str) -> str:
    """Point relative links in SKILL.md prose at the file on GitHub (code is left alone)."""

    def repl(m: re.Match) -> str:
        target = m.group(2)
        if re.match(r"^[a-z][a-z0-9+.-]*:|^#|^/", target, re.I):
            return m.group(0)
        return f"{m.group(1)}{base_url}/{target}{m.group(3)}"

    def line_fn(line: str) -> str:
        # Leave inline code spans untouched.
        parts = re.split(r"(`+[^`]*`+)", line)
        return "".join(p if p.startswith("`") else LINK_RE.sub(repl, p) for p in parts)

    return _map_prose(markdown, line_fn)


def yaml_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def no_liquid(text: str) -> str:
    """Neutralise Liquid delimiters in upstream text: Jekyll would run `{{ }}` and `{% %}` in page bodies."""
    return text.replace("{", "&#123;").replace("}", "&#125;")


def esc(text: str) -> str:
    return no_liquid(html.escape(text))


def tier_label(tier: str) -> str:
    label, css, _ = TIERS.get(tier, (tier, "", ""))
    return f'<span class="label {css}">{html.escape(label)}</span>'


def cell(text: str) -> str:
    """Escape text for a Markdown/HTML table cell."""
    return no_liquid(html.escape(" ".join(str(text).split())).replace("|", "&#124;"))


def skill_anchor(name: str) -> str:
    return f"skill-{name}"



def upstream_sources(data_plugins: list[dict]) -> dict:
    """Summarise upstream/sources.yaml for the sources page: vendored sources and link-only ones."""
    if not UPSTREAM_FILE.is_file():
        return {"vendored": [], "link_only": []}
    raw = yaml.safe_load(UPSTREAM_FILE.read_text(encoding="utf-8")) or {}
    vendored = []
    for src in raw.get("sources") or []:
        repo = src.get("repo", "")
        members = [p for p in data_plugins if (p.get("upstream") or {}).get("source_id") == src.get("id")]
        vendored.append(
            {
                "repo": repo,
                "url": f"https://github.com/{repo}",
                "ref": src.get("ref", ""),
                "publisher": src.get("publisher", ""),
                "tier": src.get("tier", ""),
                "license": src.get("license", ""),
                "note": src.get("note", ""),
                "plugins": [{"name": p["name"], "display_name": p["display_name"], "url": p["url"]} for p in members],
                "skills": sum(p["skill_count"] for p in members),
            }
        )
    link_only = [
        {"repo": e.get("repo", ""), "url": f"https://github.com/{e.get('repo', '')}", "reason": e.get("reason", "")}
        for e in raw.get("link_only") or []
    ]
    return {"vendored": vendored, "link_only": link_only}


def build_catalog_data(market: dict, plugins: list[Plugin], taxonomy: dict, repo: str, branch: str) -> dict:
    personas_of: dict[str, list[str]] = {}
    for persona in taxonomy["personas"]:
        for ref in (persona.get("plugins") or []) + (persona.get("mcp") or []):
            personas_of.setdefault(ref, [])
            if persona["id"] not in personas_of[ref]:
                personas_of[ref].append(persona["id"])

    data_plugins = []
    for order, plugin in enumerate(plugins, start=1):
        source_rel = _rel(plugin.path)
        url = f"/catalog/{plugin.name}/"
        prov = plugin.provenance or {}
        data_plugins.append(
            {
                "name": plugin.name,
                "display_name": plugin.display_name,
                "description": plugin.entry.get("description") or plugin.manifest.get("description", ""),
                "version": plugin.manifest.get("version", ""),
                "category": plugin.category,
                "category_url": f"/catalog/categories/{slugify(plugin.category)}/",
                "tags": plugin.entry.get("tags") or plugin.manifest.get("keywords") or [],
                "author": (plugin.manifest.get("author") or {}).get("name", ""),
                "license": plugin.manifest.get("license", ""),
                "tier": plugin.tier,
                "tier_label": TIERS[plugin.tier][0],
                "publisher": prov.get("publisher") or (plugin.manifest.get("author") or {}).get("name", ""),
                "upstream": {
                    "source_id": prov.get("source"),
                    "repository": prov.get("repository"),
                    "ref": prov.get("ref"),
                    "url": prov.get("url"),
                    "removed": prov.get("removed", []),
                    "note": prov.get("note", ""),
                } if plugin.vendored else None,
                "mcp": (plugin.path / ".mcp.json").is_file(),
                "personas": personas_of.get(plugin.name, []),
                "url": url,
                "source_url": f"https://github.com/{repo}/tree/{branch}/{source_rel}",
                "nav_order": order,
                "skill_count": len(plugin.skills),
                "skills": [
                    {
                        "name": s.name,
                        "description": s.description,
                        "url": f"{url}{s.name}/" if not plugin.vendored else f"{url}#{skill_anchor(s.name)}",
                        "source_url": f"https://github.com/{repo}/tree/{branch}/{_rel(s.path)}",
                        "files": s.files,
                    }
                    for s in plugin.skills
                ],
            }
        )

    by_name = {p["name"]: p for p in data_plugins}
    skill_desc = {(p["name"], s["name"]): s for p in data_plugins for s in p["skills"]}
    categories = []
    for order, c in enumerate(taxonomy["categories"], start=1):
        members = [p for p in data_plugins if p["category"] == c["name"]]
        categories.append(
            {
                "name": c["name"],
                "description": c.get("description", ""),
                "slug": slugify(c["name"]),
                "url": f"/catalog/categories/{slugify(c['name'])}/",
                "nav_order": order,
                "plugins": len(members),
                "skills": sum(p["skill_count"] for p in members),
            }
        )

    def summary(name: str) -> dict:
        p = by_name[name]
        return {k: p[k] for k in ("name", "display_name", "description", "url", "tier", "tier_label", "skill_count", "category")}

    personas = []
    for order, persona in enumerate(taxonomy["personas"], start=1):
        journeys = {}
        for journey in ("greenfield", "brownfield"):
            steps = []
            for step in persona.get(journey) or []:
                plugin_name, _, skill_name = step["skill"].partition(":")
                sk = skill_desc[(plugin_name, skill_name)]
                steps.append(
                    {
                        "title": step["title"],
                        "plugin": plugin_name,
                        "skill": skill_name,
                        "url": sk["url"],
                        "description": sk["description"],
                    }
                )
            journeys[journey] = steps
        personas.append(
            {
                "id": persona["id"],
                "title": persona["title"],
                "icon": persona.get("icon", ""),
                "summary": persona["summary"],
                "url": f"/personas/{persona['id']}/",
                "nav_order": order,
                "plugins": [summary(n) for n in persona.get("plugins") or []],
                "mcp": [summary(n) for n in persona.get("mcp") or []],
                "greenfield": journeys["greenfield"],
                "brownfield": journeys["brownfield"],
            }
        )

    scenarios, program = scenario_data(taxonomy, data_plugins, skill_desc)
    for p in data_plugins:
        p["scenarios"] = [
            {k: s[k] for k in ("id", "title", "icon", "url")}
            for s in scenarios
            if p["name"] in s["plugins"] or p["name"] in s["mcp_names"]
        ]
    for persona in personas:
        persona["scenarios"] = [
            {k: s[k] for k in ("id", "title", "icon", "url", "summary", "type", "type_label", "approach", "approach_label", "approach_icon", "industry")}
            for s in scenarios
            if persona["id"] in s["persona_ids"]
        ]

    sdlc = sdlc_data(taxonomy, data_plugins, skill_desc, scenarios)
    if sdlc:
        for persona in personas:
            row = next(r for r in sdlc["leads"] if r["id"] == persona["id"])
            persona["lifecycle"] = [
                {k: st[k] for k in ("id", "name", "icon", "url")}
                | {"leads": persona["id"] in [p["id"] for p in st["personas"]], "phases": len(row["cells"][st["id"]])}
                for st in sdlc["stages"]
            ]
        for p in data_plugins:
            p["lifecycle"] = [
                {k: st[k] for k in ("id", "name", "icon", "url")}
                for st in sdlc["stages"]
                if any(s["plugin"] == p["name"] for s in st["skills"])
            ]

    meta = market.get("metadata") or {}
    tiers = {t: sum(1 for p in plugins if p.tier == t) for t in TIERS}
    sources = sorted({(p.provenance or {}).get("repository") for p in plugins if p.vendored})
    return {
        "generated_by": "scripts/catalog.py",
        "marketplace": {
            "name": market["name"],
            "description": market.get("description") or meta.get("description", ""),
            "version": market.get("version") or meta.get("version", ""),
            "owner": (market.get("owner") or {}).get("name", ""),
        },
        "repository": repo,
        "branch": branch,
        "stats": {
            "plugins": len(plugins),
            "skills": sum(len(p.skills) for p in plugins),
            "categories": len(categories),
            "personas": len(personas),
            "sources": len(sources),
            "first_party_plugins": tiers["first-party"],
            "first_party_skills": sum(len(p.skills) for p in plugins if not p.vendored),
            "vendor_official_plugins": tiers["vendor-official"],
            "community_plugins": tiers["community"],
            "mcp_plugins": sum(1 for p in data_plugins if p["mcp"]),
            "scenarios": len(scenarios),
            "scenario_steps": sum(s["step_count"] for s in scenarios),
        },
        "tiers": [{"id": t, "label": v[0], "css": v[1], "description": v[2], "plugins": tiers[t]} for t, v in TIERS.items()],
        "sources": sources,
        "upstream": upstream_sources(data_plugins),
        "categories": categories,
        "personas": personas,
        "scenarios": scenarios,
        "program": program,
        "scenario_industries": sorted({s["industry"] for s in scenarios}),
        "scenario_types": [{"id": k, "label": v[0]} for k, v in SCENARIO_TYPES.items()],
        "scenario_approaches": [
            {
                "id": k,
                "label": v[0],
                "icon": v[1],
                "description": v[2],
                "scenarios": [
                    {f: s[f] for f in ("id", "title", "icon", "url", "type_label", "industry", "step_count")}
                    for s in scenarios
                    if s["approach"] == k
                ],
            }
            for k, v in SCENARIO_APPROACHES.items()
        ],
        "sdlc": sdlc,
        "sdlc_json": script_json(
            dict(sdlc, marketplace=market["name"], repository=repo) if sdlc else None
        ),
        "plugins": data_plugins,
    }


def scenario_data(taxonomy: dict, data_plugins: list[dict], skill_desc: dict) -> tuple[list[dict], list[dict]]:
    by_name = {p["name"]: p for p in data_plugins}
    persona_of = {p["id"]: p for p in taxonomy["personas"]}
    stage_list = taxonomy.get("stages") or []
    stage_of = {s["id"]: s for s in stage_list}

    def stage_ref(sid: str | None) -> dict | None:
        if not sid:
            return None
        st = stage_of[sid]
        return {"id": sid, "name": st["name"], "icon": st.get("icon", ""), "url": f"/sdlc/?stage={sid}"}

    def persona_ref(pid: str) -> dict:
        p = persona_of[pid]
        return {"id": pid, "title": p["title"], "icon": p.get("icon", ""), "url": f"/personas/{pid}/"}

    scenarios = []
    raw = taxonomy.get("scenarios") or []
    for order, sc in enumerate(raw, start=1):
        phases, used = [], []
        for n, ph in enumerate(sc["phases"], start=1):
            steps = []
            for st in ph["steps"]:
                plugin_name, _, skill_name = st["skill"].partition(":")
                plugin = by_name[plugin_name]
                steps.append(
                    {
                        "title": st["title"],
                        "plugin": plugin_name,
                        "plugin_title": plugin["display_name"],
                        "skill": skill_name,
                        "url": skill_desc[(plugin_name, skill_name)]["url"],
                        "tier": plugin["tier"],
                        "prompt": " ".join(st["prompt"].split()),
                        "output": st["output"],
                    }
                )
                used.append(plugin_name)
            lead = ph["lead"]
            phases.append(
                {
                    "number": n,
                    "name": ph["name"],
                    "goal": ph["goal"],
                    "gate": ph["gate"],
                    "lead": persona_of[lead]["title"] if lead in persona_of else lead,
                    "lead_url": f"/personas/{lead}/" if lead in persona_of else None,
                    "lead_id": lead if lead in persona_of else None,
                    "stage": stage_ref(ph.get("stage")),
                    "steps": steps,
                }
            )
        plugins_used = list(dict.fromkeys(used))
        mcp_names = list(sc.get("mcp") or [])
        scenarios.append(
            {
                "id": sc["id"],
                "title": sc["title"],
                "icon": sc.get("icon", ""),
                "type": sc["type"],
                "type_label": SCENARIO_TYPES[sc["type"]][0],
                "type_css": SCENARIO_TYPES[sc["type"]][1],
                "approach": sc["approach"],
                "approach_label": SCENARIO_APPROACHES[sc["approach"]][0],
                "approach_icon": SCENARIO_APPROACHES[sc["approach"]][1],
                "industry": sc["industry"],
                "audience": sc.get("audience", ""),
                "summary": " ".join(sc["summary"].split()),
                "situation": " ".join(sc["situation"].split()),
                "goals": sc["goals"],
                "prerequisites": sc["prerequisites"],
                "outcomes": sc["outcomes"],
                "guardrails": sc["guardrails"],
                "url": f"/scenarios/{sc['id']}/",
                "nav_order": order,
                "persona_ids": list(sc["personas"]),
                "personas": [persona_ref(pid) for pid in sc["personas"]],
                "phases": phases,
                "phase_count": len(phases),
                "step_count": sum(len(p["steps"]) for p in phases),
                "skill_count": len({(s["plugin"], s["skill"]) for p in phases for s in p["steps"]}),
                "plugins": plugins_used,
                "mcp_names": mcp_names,
                "mcp": [{k: by_name[n][k] for k in ("name", "display_name", "url")} for n in mcp_names],
                "community_steps": sum(1 for p in phases for s in p["steps"] if s["tier"] == "community"),
                "related": list(sc.get("related") or []),
                "lifecycle": [
                    {
                        **stage_ref(st["id"]),
                        "phases": [p["number"] for p in phases if p["stage"] and p["stage"]["id"] == st["id"]],
                    }
                    for st in stage_list
                ],
                "business_phases": sum(1 for p in phases if not p["stage"]),
            }
        )

    by_id = {s["id"]: s for s in scenarios}
    for s in scenarios:
        s["related"] = [{k: by_id[r][k] for k in ("id", "title", "icon", "url", "summary")} for r in s["related"]]
    program = [
        {
            "name": stage["name"],
            "description": stage["description"],
            "number": n,
            "scenarios": [
                {k: by_id[r][k] for k in ("id", "title", "icon", "url", "type", "type_label", "approach", "approach_label", "approach_icon")}
                for r in stage["scenarios"]
            ],
        }
        for n, stage in enumerate(taxonomy.get("program") or [], start=1)
    ]
    return scenarios, program


def sdlc_data(taxonomy: dict, data_plugins: list[dict], skill_desc: dict, scenarios: list[dict]) -> dict | None:
    """The App lifecycle page's data: stages x tracks of skills, linked to the scenario phases that use them."""
    stages_raw = taxonomy.get("stages") or []
    if not stages_raw:
        return None
    by_name = {p["name"]: p for p in data_plugins}
    persona_of = {p["id"]: p for p in taxonomy["personas"]}
    tracks = [
        {"id": t["id"], "name": t["name"], "icon": t.get("icon", ""), "description": " ".join(t["description"].split())}
        for t in taxonomy.get("tracks") or []
    ]
    track_order = {t["id"]: n for n, t in enumerate(tracks)}

    def persona_ref(pid: str) -> dict:
        p = persona_of[pid]
        return {"id": pid, "title": p["title"], "icon": p.get("icon", ""), "url": f"/personas/{pid}/"}

    # Where each skill is used in a scenario step: (plugin, skill) -> [(scenario, phase, step)].
    uses: dict[tuple[str, str], list[tuple[dict, dict, dict]]] = {}
    for sc in scenarios:
        for ph in sc["phases"]:
            for step in ph["steps"]:
                uses.setdefault((step["plugin"], step["skill"]), []).append((sc, ph, step))

    def phase_url(sc: dict, ph: dict) -> str:
        return f"{sc['url']}#phase-{ph['number']}"

    stages, all_refs, entries = [], set(), 0
    for number, st in enumerate(stages_raw, start=1):
        skills = []
        for tid, items in sorted((st.get("tracks") or {}).items(), key=lambda kv: track_order.get(kv[0], 99)):
            for item in items or []:
                plugin_name, _, skill_name = item["skill"].partition(":")
                plugin = by_name[plugin_name]
                seen = uses.get((plugin_name, skill_name), [])
                # Prefer examples from phases in this stage, then any other phase.
                ranked = sorted(seen, key=lambda u: (not (u[1]["stage"] and u[1]["stage"]["id"] == st["id"]), u[0]["nav_order"]))
                examples, shown = [], set()
                for sc, ph, step in ranked:
                    if sc["id"] in shown:
                        continue
                    shown.add(sc["id"])
                    examples.append(
                        {
                            "scenario": sc["title"],
                            "icon": sc["icon"],
                            "phase": ph["name"],
                            "url": phase_url(sc, ph),
                            "prompt": step["prompt"],
                        }
                    )
                skills.append(
                    {
                        "track": tid,
                        "ref": item["skill"],
                        "plugin": plugin_name,
                        "plugin_title": plugin["display_name"],
                        "skill": skill_name,
                        "url": skill_desc[(plugin_name, skill_name)]["url"],
                        "tier": plugin["tier"],
                        "tier_label": plugin["tier_label"],
                        "mcp": plugin["mcp"],
                        "use": " ".join(item["use"].split()),
                        "examples": examples[:3],
                    }
                )
                all_refs.add(item["skill"])
                entries += 1
        phases = [
            {
                "scenario": sc["title"],
                "scenario_id": sc["id"],
                "icon": sc["icon"],
                "approach": sc["approach"],
                "phase": ph["name"],
                "number": ph["number"],
                "lead": ph["lead"],
                "lead_id": ph["lead_id"],
                "steps": len(ph["steps"]),
                "url": phase_url(sc, ph),
            }
            for sc in scenarios
            for ph in sc["phases"]
            if ph["stage"] and ph["stage"]["id"] == st["id"]
        ]
        stages.append(
            {
                "id": st["id"],
                "number": number,
                "name": st["name"],
                "icon": st.get("icon", ""),
                "question": " ".join(st["question"].split()),
                "summary": " ".join(st["summary"].split()),
                "gate": " ".join(st["gate"].split()),
                "artifacts": st["artifacts"],
                "checklist": st["checklist"],
                "personas": [persona_ref(pid) for pid in st["personas"]],
                "mcp": [{k: by_name[n][k] for k in ("name", "display_name", "url")} for n in st.get("mcp") or []],
                "skills": skills,
                "skill_count": len(skills),
                "track_counts": {t["id"]: sum(1 for s in skills if s["track"] == t["id"]) for t in tracks},
                "phases": phases,
                "url": f"/sdlc/?stage={st['id']}",
            }
        )
    for t in tracks:
        t["skill_count"] = sum(s["track_counts"][t["id"]] for s in stages)

    coverage = [
        {
            "id": sc["id"],
            "title": sc["title"],
            "icon": sc["icon"],
            "url": sc["url"],
            "type_label": sc["type_label"],
            "approach": sc["approach"],
            "approach_label": sc["approach_label"],
            "approach_icon": sc["approach_icon"],
            "business_phases": sc["business_phases"],
            "cells": {
                life["id"]: [
                    {"number": n, "name": sc["phases"][n - 1]["name"], "steps": len(sc["phases"][n - 1]["steps"]),
                     "url": f"{sc['url']}#phase-{n}"}
                    for n in life["phases"]
                ]
                for life in sc["lifecycle"]
            },
        }
        for sc in scenarios
    ]
    leads = [
        {
            **persona_ref(p["id"]),
            "cells": {
                st["id"]: [ph for ph in st["phases"] if ph["lead_id"] == p["id"]]
                for st in stages
            },
        }
        for p in taxonomy["personas"]
    ]
    return {
        "approaches": [
            {"id": k, "label": v[0], "icon": v[1], "scenarios": sum(1 for sc in scenarios if sc["approach"] == k)}
            for k, v in SCENARIO_APPROACHES.items()
        ],
        "tracks": tracks,
        "stages": stages,
        "coverage": coverage,
        "leads": leads,
        "stats": {
            "stages": len(stages),
            "tracks": len(tracks),
            "entries": entries,
            "skills": len(all_refs),
            "phases": sum(len(s["phases"]) for s in stages),
        },
    }


def script_json(value) -> str:
    """JSON that is safe inside a <script> element and inert in Liquid output."""
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def search_index(data: dict) -> dict:
    """Compact skill index for the catalog page's client-side search."""
    return {
        "fields": ["skill", "description", "plugin", "plugin_title", "category", "tier", "url"],
        "skills": [
            [s["name"], s["description"][:300], p["name"], p["display_name"], p["category"], p["tier"], s["url"]]
            for p in data["plugins"]
            for s in p["skills"]
        ],
    }


def install_block(names: list[str], market_name: str, repo: str) -> str:
    joined = " ".join(names)
    return f"""**Claude Code** (terminal)

```bash
claude plugin marketplace add {repo}
for p in {joined}; do claude plugin install "$p@{market_name}"; done
```

**GitHub Copilot CLI**

```bash
copilot plugin marketplace add {repo}
for p in {joined}; do copilot plugin install "$p@{market_name}"; done
```
"""


def plugin_page(plugin: Plugin, pdata: dict, market_name: str, repo: str) -> str:
    title = plugin.display_name
    tags = " ".join(f'<span class="tag">{html.escape(str(t))}</span>' for t in pdata["tags"]) or "—"
    meta_rows = [
        ("Plugin ID", f"<code>{plugin.name}@{market_name}</code>"),
        ("Publisher", html.escape(pdata["publisher"])),
        ("Trust tier", f"{tier_label(plugin.tier)} {html.escape(TIERS[plugin.tier][2])}"),
        ("Skills", str(pdata["skill_count"])),
        ("Tags", tags),
        ("Source", f'<a href="{pdata["source_url"]}">{_rel(plugin.path)}</a>'),
    ]
    if plugin.vendored:
        up = pdata["upstream"]
        meta_rows.append(
            ("Upstream", f'<a href="{up["url"]}">{html.escape(up["repository"])}</a> @ <code>{up["ref"][:12]}</code>')
        )
        if up["removed"]:
            meta_rows.append(("Removed", html.escape(", ".join(up["removed"])) + " (not vendored; see Upstream sources)"))
    if pdata["mcp"]:
        meta_rows.append(("MCP servers", f'Yes: <a href="{pdata["source_url"]}/.mcp.json"><code>.mcp.json</code></a>'))
    meta = "\n".join(f"  <dt>{k}</dt><dd>{v}</dd>" for k, v in meta_rows)

    note = ""
    if plugin.vendored and pdata["upstream"].get("note"):
        note = f"\n{{: .note }}\n{no_liquid(pdata['upstream']['note'])}\n"

    if plugin.vendored:
        rows = "\n".join(
            f'<tr id="{skill_anchor(s["name"])}"><td><a href="{s["source_url"]}"><strong>{html.escape(s["name"])}</strong></a></td>'
            f"<td>{esc(s['description']) or '<em>No description upstream.</em>'}</td></tr>"
            for s in pdata["skills"]
        )
        skills = f"""Skills are vendored unchanged from upstream; follow a name to read its `SKILL.md`.

<table class="skills-table">
<thead><tr><th>Skill</th><th>When it's used</th></tr></thead>
<tbody>
{rows}
</tbody>
</table>"""
    else:
        rows = "\n".join(
            f"| [**{s['name']}**]({{{{ '{s['url']}' | relative_url }}}}) | {cell(s['description'])} |"
            for s in pdata["skills"]
        )
        skills = f"| Skill | When it's used |\n|:--|:--|\n{rows}"

    personas = ""
    if pdata["personas"]:
        links = ", ".join(f"[{pid}]({{{{ '/personas/{pid}/' | relative_url }}}})" for pid in pdata["personas"])
        personas = f"\nRecommended for: {links}.\n"
    if pdata.get("scenarios"):
        links = ", ".join(f"[{s['title']}]({{{{ '{s['url']}' | relative_url }}}})" for s in pdata["scenarios"])
        personas += f"\nUsed in scenarios: {links}.\n"
    if pdata.get("lifecycle"):
        links = ", ".join(f"[{s['icon']} {s['name']}]({{{{ '{s['url']}' | relative_url }}}})" for s in pdata["lifecycle"])
        personas += f"\nIn the app lifecycle: {links}.\n"

    return f"""---
title: {yaml_str(title)}
parent: {yaml_str(plugin.category)}
grand_parent: Catalog
has_children: {str(not plugin.vendored).lower()}
has_toc: false
nav_order: {pdata['nav_order']}
permalink: {pdata['url']}
description: {yaml_str(pdata['description'])}
---

<!-- Generated by scripts/catalog.py from {_rel(plugin.path)}. Do not edit. -->

# {title}
{{: .no_toc }}

{no_liquid(pdata['description'])}
{{: .fs-6 .fw-300 }}

<p>
  {tier_label(plugin.tier)}
  <span class="label label-purple">{html.escape(pdata['category'])}</span>
  <span class="label">v{html.escape(pdata['version'])}</span>
  <span class="label">{html.escape(pdata['license'])}</span>
</p>
{note}
<dl class="meta-grid">
{meta}
</dl>
{personas}
## Install

{install_block([plugin.name], market_name, repo)}
Inside an interactive Claude Code session the same commands are `/plugin marketplace add {repo}` and
`/plugin install {plugin.name}@{market_name}`.

**Skills only** (Copilot coding agent, VS Code, or any agent that reads skill folders)

```bash
./scripts/install-skills.sh --target copilot --plugin {plugin.name}
```

See [Install]({{{{ '/install/' | relative_url }}}}) for every option.

## Skills

{skills}
"""


def skill_page(plugin: Plugin, skill: Skill, sdata: dict, market_name: str, repo: str, branch: str) -> str:
    raw_base = f"https://github.com/{repo}/blob/{branch}/{_rel(skill.path)}"
    # The page supplies its own title, so drop the skill's leading H1 and nest the
    # remaining sections under "Instructions".
    body = re.sub(r"\A# [^\n]*\n+", "", skill.body.strip() + "\n")
    body = absolutize_links(demote_headings(body), raw_base)
    files = "\n".join(f"- [`{f}`]({raw_base}/{f})" for f in skill.files)
    return f"""---
title: {yaml_str(skill.name)}
parent: {yaml_str(plugin.display_name)}
grand_parent: {yaml_str(plugin.category)}
permalink: {sdata['url']}
description: {yaml_str(skill.description)}
---

<!-- Generated by scripts/catalog.py from {_rel(skill.path)}/SKILL.md. Do not edit. -->

# {skill.name}
{{: .no_toc }}

{skill.description}
{{: .fs-5 .fw-300 }}

<p>
  {tier_label(plugin.tier)}
  <span class="label label-purple">{html.escape(plugin.category)}</span>
  <span class="label">{html.escape(plugin.display_name)} v{html.escape(str(plugin.manifest.get('version', '')))}</span>
</p>

[View source]({sdata['source_url']}){{: .btn .btn-primary .mr-2 }}
[Back to {plugin.display_name}]({{{{ '/catalog/{plugin.name}/' | relative_url }}}}){{: .btn }}

## Use this skill

Install the **{plugin.display_name}** plugin (`{plugin.name}@{market_name}`). The agent
loads the skill on its own when a request matches its description. You can also
call it by name:

| Tool | How to call it |
|:--|:--|
| Claude Code | `/{plugin.name}:{skill.name}` |
| GitHub Copilot | Ask for it by name, e.g. "use the {skill.name} skill", or pick it from the `/` menu |

## Files

{files}

## Instructions

The full `SKILL.md` the agent receives:

<div class="skill-body" markdown="1">
{{% raw %}}
{body}
{{% endraw %}}
</div>
"""


def category_page(cdata: dict, plugins: list[dict]) -> str:
    rows = "\n".join(
        f"| [**{p['display_name']}**]({{{{ '{p['url']}' | relative_url }}}}) | {tier_label(p['tier'])} | {p['skill_count']} | {cell(p['description'])} |"
        for p in plugins
    )
    return f"""---
title: {yaml_str(cdata['name'])}
parent: Catalog
has_children: true
has_toc: false
nav_order: {cdata['nav_order']}
permalink: {cdata['url']}
description: {yaml_str(cdata['description'])}
---

<!-- Generated by scripts/catalog.py from catalog.yml. Do not edit. -->

# {cdata['name']}
{{: .no_toc }}

{cdata['description']}
{{: .fs-6 .fw-300 }}

{cdata['plugins']} plugins · {cdata['skills']} skills. [Search the whole catalog]({{{{ '/catalog/' | relative_url }}}}?category={cdata['name'].replace(' ', '+').replace('&', '%26')}).

| Plugin | Tier | Skills | Description |
|:--|:--|--:|:--|
{rows}
"""


def scenario_cards(items: list[dict]) -> str:
    if not items:
        return ""
    cards = "\n".join(
        f'  <li class="card"><div class="card-meta">{html.escape(s["type_label"])} · '
        f'<span class="approach-tag approach-{s["approach"]}">{s["approach_icon"]} {s["approach_label"]}</span> · '
        f'{html.escape(s["industry"])}</div>'
        f'<h3 class="card-title"><a href="{{{{ \'{s["url"]}\' | relative_url }}}}">{s["icon"]} {html.escape(s["title"])}</a></h3>'
        f'<p class="card-desc">{html.escape(s["summary"])}</p></li>'
        for s in items
    )
    return f"""
## End-to-end scenarios

Real-world walkthroughs where this persona leads or takes part. See all [scenarios]({{{{ '/scenarios/' | relative_url }}}}).

<ul class="card-grid">
{cards}
</ul>
"""


def persona_page(persona: dict, market_name: str, repo: str) -> str:
    def cards(items: list[dict]) -> str:
        return "\n".join(
            f'  <li class="card"><div class="card-meta">{tier_label(p["tier"])} {html.escape(p["category"])} · {p["skill_count"]} skill{"" if p["skill_count"] == 1 else "s"}</div>'
            f'<h3 class="card-title"><a href="{{{{ \'{p["url"]}\' | relative_url }}}}">{html.escape(p["display_name"])}</a></h3>'
            f'<p class="card-desc">{esc(p["description"])}</p></li>'
            for p in items
        )

    def steps(items: list[dict]) -> str:
        return "\n".join(
            f'  <li><strong>{html.escape(s["title"])}</strong>: <a href="{{{{ \'{s["url"]}\' | relative_url }}}}"><code>{s["plugin"]}:{s["skill"]}</code></a>'
            f'<br><span class="step-desc">{esc(s["description"][:260])}{"…" if len(s["description"]) > 260 else ""}</span></li>'
            for s in items
        )

    lifecycle = ""
    if persona.get("lifecycle"):
        items = []
        for st in persona["lifecycle"]:
            on = st["leads"] or st["phases"]
            count = f'<span class="ls-count">{st["phases"]}</span>' if st["phases"] else ""
            title = f'Leads {st["phases"]} scenario {plural(st["phases"], "phase")}' if st["phases"] else (
                "A lead for this stage" if st["leads"] else "Supports this stage"
            )
            items.append(
                f'  <li class="{"is-on" if on else "is-off"}">'
                + link(
                    st["url"],
                    f'<span class="ls-icon" aria-hidden="true">{st["icon"]}</span><span class="ls-name">{html.escape(st["name"])}</span>{count}',
                )
                .replace("<a ", f'<a title="{title}" ', 1)
                + "</li>"
            )
        lifecycle = f"""
## Across the app lifecycle

Highlighted stages are the ones this persona leads; the number is how many scenario phases it leads there. Select
a stage to see its skills in the [App lifecycle]({{{{ '/sdlc/' | relative_url }}}}) explorer.

<ol class="lifecycle-strip">
{chr(10).join(items)}
</ol>
"""

    names = list(dict.fromkeys([p["name"] for p in persona["plugins"]] + [p["name"] for p in persona["mcp"]]))
    managed = json.dumps(
        {
            "extraKnownMarketplaces": {market_name: {"source": {"source": "github", "repo": repo}}},
            "enabledPlugins": {f"{n}@{market_name}": True for n in names},
        },
        indent=2,
    )
    return f"""---
title: {yaml_str(persona['title'])}
layout: default
parent: Personas
nav_order: {persona['nav_order']}
has_toc: false
permalink: {persona['url']}
description: {yaml_str(persona['summary'])}
---

<!-- Generated by scripts/catalog.py from catalog.yml. Do not edit. -->

# {persona['icon']} {persona['title']}
{{: .no_toc }}

{persona['summary']}
{{: .fs-6 .fw-300 }}

## Install the whole kit

{install_block(names, market_name, repo)}
To roll the kit out to a team, put this in managed settings (Claude Code `managed-settings.json` or
the Copilot equivalent; see [Enterprise rollout]({{{{ '/enterprise/' | relative_url }}}})):

```json
{managed}
```

## Greenfield: starting something new

<ol class="steps">
{steps(persona['greenfield'])}
</ol>

## Brownfield: improving what exists

<ol class="steps">
{steps(persona['brownfield'])}
</ol>
{lifecycle}{scenario_cards(persona.get('scenarios') or [])}
## Recommended plugins

<ul class="card-grid">
{cards(persona['plugins'])}
</ul>

## MCP servers

These plugins connect the agent to live systems. See [MCP servers]({{{{ '/mcp/' | relative_url }}}}) for authentication.

<ul class="card-grid">
{cards(persona['mcp'])}
</ul>
"""


def plural(n: int, word: str) -> str:
    return word if n == 1 else word + "s"


def inline_html(text: str) -> str:
    """Escape text for HTML and render `code` spans, for prose placed inside HTML blocks."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(" ".join(text.split()), quote=False))


def link(url: str, text: str, cls: str = "") -> str:
    attr = f' class="{cls}"' if cls else ""
    return f'<a{attr} href="{{{{ \'{url}\' | relative_url }}}}">{text}</a>'


def scenario_page(sc: dict, market_name: str, repo: str) -> str:
    def bullets(items: list[str]) -> str:
        return "\n".join(f"- {' '.join(i.split())}" for i in items)

    personas = " ".join(link(p["url"], p["icon"] + " " + html.escape(p["title"]), "label") for p in sc["personas"])
    mcp = ", ".join(link(m["url"], html.escape(m["display_name"])) for m in sc["mcp"]) or "None needed"

    def stage_tag(ph: dict) -> str:
        st = ph.get("stage")
        if not st:
            return '<span class="stage-tag stage-business">💼 Business use</span>'
        return f'<span class="stage-tag">{st["icon"]} {html.escape(st["name"])}</span>'

    strip = ""
    if sc.get("lifecycle"):
        items = []
        for life in sc["lifecycle"]:
            inner = f'<span class="ls-icon" aria-hidden="true">{life["icon"]}</span><span class="ls-name">{html.escape(life["name"])}</span>'
            if life["phases"]:
                count = len(life["phases"])
                items.append(
                    f'  <li class="is-on"><a href="#phase-{life["phases"][0]}" title="{count} {plural(count, "phase")}">{inner}'
                    f'<span class="ls-count">{count}</span></a></li>'
                )
            else:
                items.append(f'  <li class="is-off" title="Not covered by this scenario">{inner}</li>')
        business = sc.get("business_phases") or 0
        verb = "phase is" if business == 1 else "phases are"
        note = f" {business} {verb} business work that uses the finished app." if business else ""
        strip = (
            f'\n<ol class="lifecycle-strip" aria-label="Lifecycle stages this scenario covers">\n{chr(10).join(items)}\n</ol>\n'
            f'<p class="lifecycle-note">Highlighted stages are where this scenario\'s phases sit in the '
            f'{link("/sdlc/", "app lifecycle")}. Select one to jump to its first phase.{note}</p>\n'
        )

    flow = []
    for ph in sc["phases"]:
        chips = "".join(f"<li><code>{html.escape(s['skill'])}</code></li>" for s in ph["steps"])
        flow.append(
            f'  <li class="e2e-phase"><a href="#phase-{ph["number"]}">'
            f'<span class="e2e-num">{ph["number"]}</span>'
            f'{stage_tag(ph)}'
            f'<span class="e2e-name">{html.escape(ph["name"])}</span>'
            f'<span class="e2e-lead">{html.escape(ph["lead"])}</span></a>'
            f'<ul class="e2e-skills">{chips}</ul>'
            f'<span class="e2e-gate">{inline_html(ph["gate"])}</span></li>'
        )

    walkthrough = []
    for ph in sc["phases"]:
        lead = link(ph["lead_url"], html.escape(ph["lead"])) if ph["lead_url"] else html.escape(ph["lead"])
        if ph.get("stage"):
            stage_link = link(ph["stage"]["url"], f'{ph["stage"]["icon"]} {html.escape(ph["stage"]["name"])}', "stage-tag")
        else:
            stage_link = '<span class="stage-tag stage-business">💼 Business use</span>'
        steps = []
        for s in ph["steps"]:
            tier = "" if s["tier"] == "first-party" else " " + tier_label(s["tier"])
            skill_link = link(s["url"], "<code>" + s["plugin"] + ":" + s["skill"] + "</code>", "step-skill")
            steps.append(
                f'  <li class="scenario-step">\n'
                f'    <div class="step-head"><strong>{html.escape(s["title"])}</strong> {skill_link}{tier}</div>\n'
                f'    <div class="step-row step-ask"><span class="step-k">Ask</span><span>“{inline_html(s["prompt"])}”</span></div>\n'
                f'    <div class="step-row"><span class="step-k">You get</span><span>{inline_html(s["output"])}</span></div>\n'
                f"  </li>"
            )
        walkthrough.append(
            f"""### {ph['number']}. {ph['name']}
{{: #phase-{ph['number']} }}

<p class="phase-meta">{stage_link} <span class="step-k">Led by</span> {lead} <span class="phase-goal">{inline_html(ph['goal'])}</span></p>

<ol class="scenario-steps">
{chr(10).join(steps)}
</ol>

<p class="phase-gate"><span class="step-k">Gate</span> {inline_html(ph['gate'])}</p>
"""
        )

    names = list(dict.fromkeys(sc["plugins"] + sc["mcp_names"]))
    community = ""
    if sc["community_steps"]:
        community = (
            f"\n{{: .warning }}\n{sc['community_steps']} step(s) use community-tier skills. The recommended managed "
            f"settings in [Enterprise rollout]({{{{ '/enterprise/' | relative_url }}}}) keep community plugins off: "
            "review those skills before enabling them, or do those steps by hand.\n"
        )
    audience = f"\n**Who does the work:** {sc['audience']}.\n" if sc["audience"] else ""
    related = "\n".join(
        f'  <li class="card"><h3 class="card-title">{link(r["url"], r["icon"] + " " + html.escape(r["title"]))}</h3>'
        f'<p class="card-desc">{html.escape(r["summary"])}</p></li>'
        for r in sc["related"]
    )
    return f"""---
title: {yaml_str(sc['title'])}
layout: default
parent: Scenarios
nav_order: {sc['nav_order']}
has_toc: false
permalink: {sc['url']}
description: {yaml_str(sc['summary'])}
---

<!-- Generated by scripts/catalog.py from scenarios.yml. Do not edit. -->

# {sc['icon']} {sc['title']}
{{: .no_toc }}

{sc['summary']}
{{: .fs-6 .fw-300 }}

<p class="scenario-badges"><span class="label {sc['type_css']}">{sc['type_label']}</span> <a class="approach-tag approach-{sc['approach']}" href="{{{{ '/scenarios/?approach={sc['approach']}' | relative_url }}}}" title="All {sc['approach_label'].lower()} scenarios">{sc['approach_icon']} {sc['approach_label']}</a> <span class="label label-purple">{html.escape(sc['industry'])}</span> {personas}</p>

<ul class="scenario-glance">
  <li><span class="glance-num">{sc['phase_count']}</span> {plural(sc['phase_count'], 'phase')}</li>
  <li><span class="glance-num">{sc['step_count']}</span> {plural(sc['step_count'], 'step')}</li>
  <li><span class="glance-num">{sc['skill_count']}</span> {plural(sc['skill_count'], 'skill')}</li>
  <li><span class="glance-num">{len(sc['mcp'])}</span> {plural(len(sc['mcp']), 'MCP server')}</li>
</ul>
{strip}
## The situation

{sc['situation']}
{audience}
## Goals

{bullets(sc['goals'])}

## End-to-end flow

Each card is a phase, in order: who leads it, the skills it uses and the gate that ends it. Select a phase to jump to its steps.

<ol class="e2e-flow">
{chr(10).join(flow)}
</ol>

## Before you start

{bullets(sc['prerequisites'])}

**MCP servers used:** {mcp}

### Install the scenario kit

{install_block(names, market_name, repo)}
**Skills only** (Copilot coding agent, VS Code, or any agent that reads skill folders) installs just the
{sc['skill_count']} {plural(sc['skill_count'], 'skill')} this scenario uses:

```bash
./scripts/install-skills.sh --target copilot --scenario {sc['id']}
```
{community}
## Walkthrough

Each step names the skill to use, an example of what to ask, and what you should get back. Adapt the
prompts to your own systems; keep the gates.

{chr(10).join(walkthrough)}
## Measure success

These are the measures to track for this scenario, not reported results.

{bullets(sc['outcomes'])}

## Guardrails

{bullets(sc['guardrails'])}

## Related scenarios

<ul class="card-grid">
{related}
</ul>
"""


def write_site(market: dict, plugins: list[Plugin], taxonomy: dict, repo: str, branch: str) -> None:
    data = build_catalog_data(market, plugins, taxonomy, repo, branch)
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)
    INDEX_FILE.write_text(json.dumps(search_index(data), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")

    # Remove previously generated pages, keep the hand-written index pages.
    if CATALOG_DIR.is_dir():
        for child in CATALOG_DIR.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
    for generated in (PERSONAS_DIR, SCENARIOS_DIR):
        if generated.is_dir():
            for child in generated.iterdir():
                if child.is_file() and child.name != "index.md":
                    child.unlink()
    CATALOG_DIR.mkdir(parents=True, exist_ok=True)
    PERSONAS_DIR.mkdir(parents=True, exist_ok=True)
    SCENARIOS_DIR.mkdir(parents=True, exist_ok=True)

    market_name = market["name"]
    for plugin, pdata in zip(plugins, data["plugins"]):
        out = CATALOG_DIR / plugin.name
        out.mkdir(parents=True, exist_ok=True)
        (out / "index.md").write_text(plugin_page(plugin, pdata, market_name, repo), encoding="utf-8")
        if plugin.vendored:
            continue
        for skill, sdata in zip(plugin.skills, pdata["skills"]):
            (out / f"{skill.name}.md").write_text(
                skill_page(plugin, skill, sdata, market_name, repo, branch), encoding="utf-8"
            )
    cat_dir = CATALOG_DIR / "categories"
    cat_dir.mkdir(exist_ok=True)
    for cdata in data["categories"]:
        members = [p for p in data["plugins"] if p["category"] == cdata["name"]]
        (cat_dir / f"{cdata['slug']}.md").write_text(category_page(cdata, members), encoding="utf-8")
    for persona in data["personas"]:
        (PERSONAS_DIR / f"{persona['id']}.md").write_text(persona_page(persona, market_name, repo), encoding="utf-8")
    for sc in data["scenarios"]:
        (SCENARIOS_DIR / f"{sc['id']}.md").write_text(scenario_page(sc, market_name, repo), encoding="utf-8")
    print(
        f"Generated catalog for {data['stats']['plugins']} plugins, {data['stats']['skills']} skills, "
        f"{len(data['categories'])} categories, {len(data['personas'])} personas and "
        f"{len(data['scenarios'])} scenarios"
    )


# ---------------------------------------------------------------------- scaffolding


def cmd_new_plugin(args: argparse.Namespace) -> int:
    report = Report()
    if not check_name(args.name, "new-plugin", report, "plugin"):
        report.print()
        return 1
    plugin_dir = PLUGINS_DIR / args.name
    if plugin_dir.exists():
        print(f"{_rel(plugin_dir)} already exists")
        return 1
    market = json.loads(MARKETPLACE_FILE.read_text(encoding="utf-8"))
    (plugin_dir / ".claude-plugin").mkdir(parents=True)
    (plugin_dir / "skills").mkdir()
    manifest = {
        "name": args.name,
        "displayName": args.display_name or args.name.replace("-", " ").title(),
        "version": "0.1.0",
        "description": args.description,
        "author": {"name": args.owner},
        "license": args.license,
        "keywords": args.tag or [],
    }
    (plugin_dir / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    market["plugins"].append(
        {
            "name": args.name,
            "source": f"./plugins/{args.name}",
            "description": args.description,
            "category": args.category,
            "tags": args.tag or [],
        }
    )
    MARKETPLACE_FILE.write_text(json.dumps(market, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Created {_rel(plugin_dir)} and registered it in {_rel(MARKETPLACE_FILE)}.")
    print(f"Next: python3 scripts/catalog.py new-skill {args.name} <skill-name>")
    return 0


def cmd_new_skill(args: argparse.Namespace) -> int:
    report = Report()
    if not check_name(args.name, "new-skill", report, "skill"):
        report.print()
        return 1
    plugin_dir = PLUGINS_DIR / args.plugin
    if not (plugin_dir / ".claude-plugin" / "plugin.json").is_file():
        print(f"Plugin '{args.plugin}' not found. Create it with: python3 scripts/catalog.py new-plugin {args.plugin} ...")
        return 1
    _, plugins = load_marketplace(Report())
    for plugin in plugins:
        for skill in plugin.skills:
            if skill.name == args.name:
                print(f"Skill name '{args.name}' is already used by plugin '{plugin.name}'.")
                return 1
    skill_dir = plugin_dir / "skills" / args.name
    skill_dir.mkdir(parents=True)
    template = SKILL_TEMPLATE.read_text(encoding="utf-8")
    title = args.name.replace("-", " ").capitalize()
    content = template.replace("skill-name", args.name, 1).replace("# Skill title", f"# {title}", 1)
    if args.description:
        line = "description: " + yaml_str(args.description)
        content = re.sub(r"(?m)^description: .*$", lambda _: line, content, count=1)
    (skill_dir / "SKILL.md").write_text(content, encoding="utf-8")
    print(f"Created {_rel(skill_dir / 'SKILL.md')}. Edit it, then run: make validate")
    return 0


# ------------------------------------------------------------------- version check


def _semver_key(version: str) -> tuple:
    core = re.split(r"[-+]", version, maxsplit=1)[0]
    try:
        major, minor, patch = (int(x) for x in core.split("."))
    except ValueError:
        return (0, 0, 0, 0)
    # A release sorts after its pre-releases (1.0.0-rc.1 < 1.0.0).
    return (major, minor, patch, 0 if "-" in version.split("+")[0] else 1)


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def cmd_check_versions(args: argparse.Namespace) -> int:
    """Claude Code and Copilot only ship an update when plugin.json's version changes."""
    merge_base = _git("merge-base", args.base, "HEAD")
    if merge_base.returncode != 0:
        print(f"Cannot find a merge base with '{args.base}': {merge_base.stderr.strip()}")
        return 2
    base = merge_base.stdout.strip()
    diff = _git("diff", "--name-only", base, "--", "plugins/")
    changed = sorted({Path(f).parts[1] for f in diff.stdout.split() if len(Path(f).parts) > 2})
    if not changed:
        print("✓ No plugin changes; no version bump needed")
        return 0

    failures = 0
    for name in changed:
        manifest = PLUGINS_DIR / name / ".claude-plugin" / "plugin.json"
        if not manifest.is_file():
            print(f"  removed  {name}")
            continue
        new = str(json.loads(manifest.read_text(encoding="utf-8")).get("version", ""))
        old_blob = _git("show", f"{base}:plugins/{name}/.claude-plugin/plugin.json")
        if old_blob.returncode != 0:
            print(f"  new      {name} {new}")
            continue
        old = str(json.loads(old_blob.stdout).get("version", ""))
        if new != old and _semver_key(new) >= _semver_key(old):
            print(f"  bumped   {name} {old} -> {new}")
        else:
            failures += 1
            print(
                f"  error    {name} changed but its version is still {new or '(missing)'} (was {old}). "
                f"Bump 'version' in plugins/{name}/.claude-plugin/plugin.json, or users won't receive the change."
            )
    if failures:
        print(f"✗ {failures} plugin(s) need a version bump")
        return 1
    print("✓ Every changed plugin has a new version")
    return 0


# ------------------------------------------------------------------------- commands


def cmd_validate(args: argparse.Namespace) -> int:
    report = Report()
    market, plugins = load_marketplace(report)
    taxonomy = load_taxonomy(plugins, report)
    scenarios = load_scenarios(plugins, taxonomy["personas"], report)["scenarios"]
    sdlc = load_sdlc(plugins, taxonomy["personas"], scenarios, report)
    report.print(verbose=args.verbose)
    skills = sum(len(p.skills) for p in plugins)
    vendored = sum(1 for p in plugins if p.vendored)
    if args.strict and report.warnings:
        report.errors.append("warnings are treated as errors (--strict)")
    notices = f", {len(report.notices)} upstream notice(s)" + ("" if args.verbose else " (--verbose to list)")
    if report.errors:
        print(f"✗ Validation failed: {len(report.errors)} error(s), {len(report.warnings)} warning(s){notices}")
        return 1
    print(
        f"✓ {market['name']}: {len(plugins)} plugins ({len(plugins) - vendored} first-party, {vendored} vendored), "
        f"{skills} skills, {len(scenarios)} scenarios, {len(sdlc['stages'])} lifecycle stages, "
        f"{len(report.warnings)} warning(s){notices}"
    )
    return 0


def cmd_build_site(args: argparse.Namespace) -> int:
    report = Report()
    market, plugins = load_marketplace(report)
    taxonomy = load_taxonomy(plugins, report)
    taxonomy.update(load_scenarios(plugins, taxonomy["personas"], report))
    taxonomy.update(load_sdlc(plugins, taxonomy["personas"], taxonomy["scenarios"], report))
    report.print()
    if report.errors:
        print(f"✗ Not building the site: {len(report.errors)} validation error(s)")
        return 1
    write_site(market, plugins, taxonomy, args.repo or git_repo_slug(), args.branch)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("validate", help="validate manifests and skills")
    p.add_argument("--strict", action="store_true", help="treat warnings as errors")
    p.add_argument("--verbose", action="store_true", help="also list notices about vendored upstream skills")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("build-site", help="generate the catalog pages for the Jekyll site")
    p.add_argument("--repo", help="GitHub owner/repo for links (default: $GITHUB_REPOSITORY or git remote)")
    p.add_argument("--branch", default=os.environ.get("CATALOG_BRANCH", "main"), help="branch for source links")
    p.set_defaults(func=cmd_build_site)

    p = sub.add_parser("check-versions", help="require a version bump for plugins changed since --base")
    p.add_argument("--base", default="origin/main", help="git ref to compare against (default: origin/main)")
    p.set_defaults(func=cmd_check_versions)

    p = sub.add_parser("new-plugin", help="scaffold a plugin and add it to marketplace.json")
    p.add_argument("name")
    p.add_argument("--description", required=True)
    p.add_argument("--category", required=True)
    p.add_argument("--owner", required=True, help="owning team, e.g. 'Platform Engineering'")
    p.add_argument("--display-name")
    p.add_argument("--license", default="Apache-2.0")
    p.add_argument("--tag", action="append", help="repeatable")
    p.set_defaults(func=cmd_new_plugin)

    p = sub.add_parser("new-skill", help="scaffold a skill in an existing plugin")
    p.add_argument("plugin")
    p.add_argument("name")
    p.add_argument("--description")
    p.set_defaults(func=cmd_new_skill)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
