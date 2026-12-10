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


def tier_label(tier: str) -> str:
    label, css, _ = TIERS.get(tier, (tier, "", ""))
    return f'<span class="label {css}">{html.escape(label)}</span>'


def cell(text: str) -> str:
    """Escape text for a Markdown/HTML table cell."""
    return html.escape(" ".join(str(text).split())).replace("|", "&#124;")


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
        },
        "tiers": [{"id": t, "label": v[0], "css": v[1], "description": v[2], "plugins": tiers[t]} for t, v in TIERS.items()],
        "sources": sources,
        "upstream": upstream_sources(data_plugins),
        "categories": categories,
        "personas": personas,
        "plugins": data_plugins,
    }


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
        note = f"\n{{: .note }}\n{pdata['upstream']['note']}\n"

    if plugin.vendored:
        rows = "\n".join(
            f'<tr id="{skill_anchor(s["name"])}"><td><a href="{s["source_url"]}"><strong>{html.escape(s["name"])}</strong></a></td>'
            f"<td>{html.escape(s['description']) or '<em>No description upstream.</em>'}</td></tr>"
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

{pdata['description']}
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


def persona_page(persona: dict, market_name: str, repo: str) -> str:
    def cards(items: list[dict]) -> str:
        return "\n".join(
            f'  <li class="card"><div class="card-meta">{tier_label(p["tier"])} {html.escape(p["category"])} · {p["skill_count"]} skill{"" if p["skill_count"] == 1 else "s"}</div>'
            f'<h3 class="card-title"><a href="{{{{ \'{p["url"]}\' | relative_url }}}}">{html.escape(p["display_name"])}</a></h3>'
            f'<p class="card-desc">{html.escape(p["description"])}</p></li>'
            for p in items
        )

    def steps(items: list[dict]) -> str:
        return "\n".join(
            f'  <li><strong>{html.escape(s["title"])}</strong>: <a href="{{{{ \'{s["url"]}\' | relative_url }}}}"><code>{s["plugin"]}:{s["skill"]}</code></a>'
            f'<br><span class="step-desc">{html.escape(s["description"][:260])}{"…" if len(s["description"]) > 260 else ""}</span></li>'
            for s in items
        )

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
    if PERSONAS_DIR.is_dir():
        for child in PERSONAS_DIR.iterdir():
            if child.is_file() and child.name != "index.md":
                child.unlink()
    CATALOG_DIR.mkdir(parents=True, exist_ok=True)
    PERSONAS_DIR.mkdir(parents=True, exist_ok=True)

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
    print(
        f"Generated catalog for {data['stats']['plugins']} plugins, {data['stats']['skills']} skills, "
        f"{len(data['categories'])} categories and {len(data['personas'])} personas"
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
    load_taxonomy(plugins, report)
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
        f"{skills} skills, {len(report.warnings)} warning(s){notices}"
    )
    return 0


def cmd_build_site(args: argparse.Namespace) -> int:
    report = Report()
    market, plugins = load_marketplace(report)
    taxonomy = load_taxonomy(plugins, report)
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
