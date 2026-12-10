#!/usr/bin/env python3
"""Vendor upstream Agent Skills plugins into this marketplace.

Reads upstream/sources.yaml, checks out every source repository at its pinned
commit, and copies the selected plugins into plugins/<name>/:

  * a clean .claude-plugin/plugin.json (read by Claude Code and the Copilot CLI);
    other manifest variants (.plugin/, .codex-plugin/, root plugin.json ...) are dropped
  * hooks removed unless the source sets keep_hooks: true
  * MCP servers normalised into .mcp.json
  * the upstream licence files copied next to the content
  * .upstream.json recording where every file came from

Vendored entries in .claude-plugin/marketplace.json are regenerated; first-party
entries (plugins without .upstream.json) are left untouched and keep their order.

Subcommands:

    sync [--only ID]... [--cache DIR] [--offline]   vendor sources at their pinned refs
    bump [--only ID]...                             move pinned refs to the upstream default branch
    list                                            show sources, refs and tiers
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML is required: pip install -r scripts/requirements.txt")

ROOT = Path(__file__).resolve().parent.parent
SOURCES_FILE = ROOT / "upstream" / "sources.yaml"
MARKETPLACE_FILE = ROOT / ".claude-plugin" / "marketplace.json"
PLUGINS_DIR = ROOT / "plugins"
PROVENANCE = ".upstream.json"
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MANIFEST_CANDIDATES = (
    ".claude-plugin/plugin.json",
    "plugin.json",
    ".github/plugin/plugin.json",
    ".plugin/plugin.json",
)
TIERS = ("first-party", "vendor-official", "community")


class SyncError(Exception):
    pass


# --------------------------------------------------------------------------- git


def run(*cmd: str, cwd: Path | None = None) -> str:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise SyncError(f"{' '.join(cmd)} failed: {proc.stderr.strip() or proc.stdout.strip()}")
    return proc.stdout.strip()


def checkout(repo: str, ref: str, cache: Path, offline: bool) -> Path:
    """Return a working tree of repo at ref, cloning or fetching into cache as needed."""
    path = cache / repo
    fresh = False
    if not (path / ".git").exists():
        if offline:
            raise SyncError(f"{repo} is not in {cache} and --offline was given")
        path.parent.mkdir(parents=True, exist_ok=True)
        run("git", "clone", "--quiet", "--filter=blob:none", "--no-checkout", f"https://github.com/{repo}.git", str(path))
        fresh = True  # --no-checkout leaves an empty working tree even when HEAD is already the pinned ref
    head = run("git", "rev-parse", "HEAD", cwd=path) if (path / ".git").exists() else ""
    if fresh or head != ref:
        has_ref = subprocess.run(["git", "cat-file", "-e", f"{ref}^{{commit}}"], cwd=path, capture_output=True).returncode == 0
        if not has_ref:
            if offline:
                raise SyncError(f"{repo}@{ref[:12]} is not available offline")
            run("git", "fetch", "--quiet", "origin", ref, cwd=path)
        run("git", "-c", "advice.detachedHead=false", "checkout", "--quiet", "--force", "--detach", ref, cwd=path)
    return path


# ------------------------------------------------------------------------- helpers


def read_gallery_metadata(plugin_src: Path) -> dict:
    """Map a skills-gallery metadata.json (name, description, tags, version) onto manifest keys."""
    path = plugin_src / "metadata.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}
    out = {}
    if isinstance(data.get("name"), str):
        out["displayName"] = data["name"]
    for key in ("description", "version"):
        if isinstance(data.get(key), str):
            out[key] = data[key]
    if isinstance(data.get("tags"), list):
        out["keywords"] = [str(t) for t in data["tags"]]
    return out


def read_manifest(plugin_src: Path) -> dict:
    for rel in MANIFEST_CANDIDATES:
        candidate = plugin_src / rel
        if candidate.is_file():
            try:
                data = json.loads(candidate.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                raise SyncError(f"{candidate}: invalid JSON: {exc}") from exc
            return data if isinstance(data, dict) else {}
    return read_gallery_metadata(plugin_src)


def has_hooks(plugin_src: Path, manifest: dict) -> bool:
    return bool(manifest.get("hooks")) or (plugin_src / "hooks").exists() or (plugin_src / "hooks.json").exists()


def make_ignore(excludes: list[str], max_bytes: int, skipped: list[str], base: Path):
    def ignore(directory: str, names: list[str]) -> set[str]:
        out = set()
        for name in names:
            full = Path(directory) / name
            if name in ("node_modules", ".git", ".DS_Store", "__pycache__") or any(fnmatch.fnmatch(name, p) for p in excludes if "/" not in p and p.startswith("*")):
                out.add(name)
            elif full.is_file() and full.stat().st_size > max_bytes:
                skipped.append(str(full.relative_to(base)))
                out.add(name)
        return out

    return ignore


def copy_entry(src: Path, dst: Path, ignore, base: Path, max_bytes: int, skipped: list[str]) -> None:
    if src.is_symlink() and not src.exists():
        return  # dangling link
    if src.is_dir():
        shutil.copytree(src, dst, symlinks=False, ignore=ignore, ignore_dangling_symlinks=True, dirs_exist_ok=True)
    elif src.is_file():
        if src.stat().st_size > max_bytes:
            skipped.append(str(src.relative_to(base)))
            return
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def content_hash(directory: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(p for p in directory.rglob("*") if p.is_file()):
        rel = path.relative_to(directory).as_posix()
        if rel in (".claude-plugin/plugin.json", PROVENANCE):
            continue
        digest.update(rel.encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()[:8]


def base_version(version) -> str:
    version = str(version or "").strip()
    match = re.match(r"^(\d+)\.(\d+)\.(\d+)(-[0-9A-Za-z.-]+)?", version)
    if match:
        return match.group(0)
    match = re.match(r"^(\d+)(?:\.(\d+))?$", version)
    if match:
        return f"{match.group(1)}.{match.group(2) or 0}.0"
    return "0.0.0"


def clip(text: str, limit: int = 1024) -> str:
    text = " ".join(str(text or "").split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    return (cut[: cut.rfind(". ") + 1] if ". " in cut else cut.rstrip()) or cut


def is_vendored(plugin_dir: Path) -> bool:
    return (plugin_dir / PROVENANCE).is_file()


def skill_names(skills_dir: Path) -> set[str]:
    if not skills_dir.is_dir():
        return set()
    return {p.name for p in skills_dir.iterdir() if (p / "SKILL.md").is_file()}


def readme_words(path: Path) -> int:
    return len(path.read_text(encoding="utf-8", errors="replace").split()) if path.is_file() else 0


# ---------------------------------------------------------------------- vendoring


def normalize_skill_dirs(skills_dst: Path) -> None:
    """Rename skill folders whose names are not valid skill names (spaces, capitals).

    The frontmatter name is used when it is valid, otherwise a slug of the folder name.
    """
    if not skills_dst.is_dir():
        return
    for d in sorted(p for p in skills_dst.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()):
        if NAME_RE.match(d.name):
            continue
        fm = re.search(r"^name:\s*[\"']?([^\"'\n]+?)[\"']?\s*$", (d / "SKILL.md").read_text(encoding="utf-8", errors="replace"), re.M)
        candidate = fm.group(1).strip() if fm else ""
        if not NAME_RE.match(candidate):
            candidate = re.sub(r"[^a-z0-9]+", "-", d.name.lower()).strip("-")
        target = skills_dst / candidate
        if candidate and not target.exists():
            d.rename(target)


def vendor_plugin(source: dict, spec: dict, repo_dir: Path, plugin_src: Path, defaults: dict) -> dict:
    manifest = read_manifest(plugin_src)
    rel_path = plugin_src.relative_to(repo_dir).as_posix() if plugin_src != repo_dir else "."
    name = spec.get("name") or manifest.get("name") or plugin_src.name
    if not NAME_RE.match(name) or len(name) > 64:
        raise SyncError(f"{source['id']}: plugin name '{name}' is not a valid plugin name; set `name:` in sources.yaml")
    dest = PLUGINS_DIR / name
    if dest.exists() and not is_vendored(dest):
        raise SyncError(f"{source['id']}: plugins/{name} is a first-party plugin; set a different `name:` in sources.yaml")

    keep_hooks = bool(spec.get("keep_hooks"))
    excludes = list(defaults.get("exclude", [])) + list(source.get("exclude", [])) + list(spec.get("exclude", []))
    if keep_hooks:
        excludes = [e for e in excludes if e not in ("hooks", "hooks.json")]
    max_bytes = int(defaults.get("max_file_bytes", 5_000_000))
    skipped: list[str] = []
    ignore = make_ignore(excludes, max_bytes, skipped, plugin_src)

    staging = PLUGINS_DIR / f".staging-{name}"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)

    include = spec.get("include")
    for entry in sorted(plugin_src.iterdir(), key=lambda p: p.name):
        if include is not None:
            if entry.name not in include and not (entry.name == "skills" and not spec.get("skills_dir")):
                continue
        elif entry.name in excludes:
            continue
        copy_entry(entry, staging / entry.name, ignore, plugin_src, max_bytes, skipped)

    # Skills: an explicit folder, an explicit list in the manifest, or skills/.
    skills_dst = staging / "skills"
    if spec.get("flat_skills"):
        # Skill folders sit at the plugin root instead of under skills/.
        for d in sorted(p for p in staging.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()):
            skills_dst.mkdir(exist_ok=True)
            d.rename(skills_dst / d.name)
    if spec.get("skills_dir"):
        # A folder of skills, or a glob such as Skills/*/* when each skill is nested.
        pattern = spec["skills_dir"] if "*" in spec["skills_dir"] else f"{spec['skills_dir']}/*"
        for skill in sorted(p for p in repo_dir.glob(pattern) if (p / "SKILL.md").is_file()):
            copy_entry(skill, skills_dst / skill.name, ignore, repo_dir, max_bytes, skipped)
    listed = manifest.get("skills")
    if isinstance(listed, list) and listed and not spec.get("skills_dir"):
        wanted: set[str] = set()
        for item in listed:
            item_path = (plugin_src / str(item)).resolve()
            if item_path == (plugin_src / "skills").resolve():
                wanted = set()
                break
            wanted.add(item_path.name)
            if item_path.is_dir() and (item_path / "SKILL.md").is_file() and not (skills_dst / item_path.name).exists():
                copy_entry(item_path, skills_dst / item_path.name, ignore, plugin_src, max_bytes, skipped)
        if wanted and skills_dst.is_dir():
            for d in skills_dst.iterdir():
                if d.is_dir() and d.name not in wanted:
                    shutil.rmtree(d)
    normalize_skill_dirs(skills_dst)
    if not skill_names(skills_dst):
        shutil.rmtree(staging)
        raise SyncError(f"{source['id']}: {rel_path} has no skills")

    # MCP servers -> .mcp.json
    mcp_servers = None
    if isinstance(manifest.get("mcpServers"), dict):
        mcp_servers = manifest["mcpServers"]
    elif (staging / ".mcp.json").is_file():
        mcp_servers = None  # already in the right place
    elif (staging / "mcp.json").is_file():
        data = json.loads((staging / "mcp.json").read_text(encoding="utf-8"))
        mcp_servers = data.get("mcpServers", data)
    if mcp_servers:
        (staging / ".mcp.json").write_text(json.dumps({"mcpServers": mcp_servers}, indent=2) + "\n", encoding="utf-8")
    if (staging / "mcp.json").is_file() and (staging / ".mcp.json").is_file():
        (staging / "mcp.json").unlink()

    # Licence files from the repository root.
    for lic in source.get("license_files", []):
        src = repo_dir / lic
        if src.is_file() and not (staging / lic).exists():
            shutil.copy2(src, staging / lic)

    upstream_url = f"https://github.com/{source['repo']}/tree/{source['ref']}" + ("" if rel_path == "." else f"/{rel_path}")
    description = clip(spec.get("description") or manifest.get("description") or f"{name} skills from {source['repo']}.")
    if readme_words(staging / "README.md") < 40:
        skills = sorted(skill_names(skills_dst))
        (staging / "README.md").write_text(
            f"# {spec.get('display_name') or name}\n\n{description}\n\n"
            f"Vendored from [{source['repo']}]({upstream_url}) by `scripts/sync_upstream.py`. "
            f"Published by {source['publisher']} under {source['license']}. "
            "Do not edit these files here: change `upstream/sources.yaml` and run the sync again.\n\n"
            "## Skills\n\n" + "\n".join(f"- `{s}`" for s in skills) + "\n",
            encoding="utf-8",
        )

    removed = []
    if not keep_hooks and has_hooks(plugin_src, manifest):
        removed.append("hooks")

    author = manifest.get("author")
    if not (isinstance(author, dict) and author.get("name")):
        author = {"name": source["publisher"]}
    clean = {
        "name": name,
        "displayName": spec.get("display_name") or manifest.get("displayName"),
        "version": "0.0.0",
        "description": description,
        "author": {k: v for k, v in author.items() if k in ("name", "email", "url")},
        "homepage": upstream_url,
        "repository": f"https://github.com/{source['repo']}",
        "license": manifest.get("license") or source["license"],
        "keywords": [str(k) for k in (manifest.get("keywords") or [])][:12],
    }
    for key in ("lspServers",):
        if manifest.get(key):
            clean[key] = manifest[key]
    if keep_hooks and manifest.get("hooks"):
        clean["hooks"] = manifest["hooks"]
    if manifest.get("extensions") and (staging / "com.github.copilot").exists():
        clean["extensions"] = manifest["extensions"]
    clean = {k: v for k, v in clean.items() if v not in (None, [], "")}

    provenance = {
        "source": source["id"],
        "repository": source["repo"],
        "ref": source["ref"],
        "path": rel_path,
        "url": upstream_url,
        "publisher": source["publisher"],
        "tier": spec.get("tier") or source["tier"],
        "license": clean["license"],
        "upstream_name": manifest.get("name") or name,
        "upstream_version": str(manifest.get("version") or spec.get("version") or ""),
        "removed": removed,
        "skipped_files": sorted(skipped),
    }
    if source.get("note"):
        provenance["note"] = source["note"]
    return finalize(staging, dest, clean, provenance, manifest.get("version") or spec.get("version"), spec, source)


def finalize(staging: Path, dest: Path, clean: dict, provenance: dict, upstream_version, spec: dict, source: dict) -> dict:
    (staging / PROVENANCE).write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    clean["version"] = f"{base_version(upstream_version)}+{content_hash(staging)}"
    (staging / ".claude-plugin").mkdir(exist_ok=True)
    (staging / ".claude-plugin" / "plugin.json").write_text(json.dumps(clean, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if dest.exists():
        shutil.rmtree(dest)
    staging.rename(dest)
    return {
        "name": clean["name"],
        "source": f"./plugins/{clean['name']}",
        "description": clean["description"],
        "category": spec.get("category") or source.get("category") or "Other",
        "tags": clean.get("keywords", [])[:6],
    }


def vendor_collection(source: dict, repo_dir: Path, defaults: dict, taken: set[str]) -> list[dict]:
    coll = source["collection"]
    skills_root = repo_dir / coll["skills_dir"]
    buckets = coll["buckets"]
    meta: dict[str, dict] = {}
    for b in buckets:
        if b.get("description") and b["name"] not in meta:
            meta[b["name"]] = b
    assigned: dict[str, list[Path]] = {}
    duplicates: list[str] = []
    for skill in sorted(p for p in skills_root.iterdir() if (p / "SKILL.md").is_file()):
        if skill.name in taken:
            duplicates.append(skill.name)
            continue
        for b in buckets:
            if re.search(b["match"], skill.name):
                assigned.setdefault(b["name"], []).append(skill)
                break

    max_bytes = int(defaults.get("max_file_bytes", 5_000_000))
    entries = []
    order = list(dict.fromkeys(b["name"] for b in buckets if b.get("description")))
    for bucket in sorted(assigned, key=lambda b: order.index(b) if b in order else len(order)):
        skills = assigned[bucket]
        info = meta.get(bucket)
        if not info:
            raise SyncError(f"{source['id']}: bucket '{bucket}' needs a description and category")
        name = f"{coll.get('prefix', '')}{bucket}"
        dest = PLUGINS_DIR / name
        if dest.exists() and not is_vendored(dest):
            raise SyncError(f"{source['id']}: plugins/{name} is a first-party plugin")
        staging = PLUGINS_DIR / f".staging-{name}"
        if staging.exists():
            shutil.rmtree(staging)
        skipped: list[str] = []
        ignore = make_ignore([], max_bytes, skipped, skills_root)
        for skill in skills:
            copy_entry(skill, staging / "skills" / skill.name, ignore, skills_root, max_bytes, skipped)
        for lic in source.get("license_files", []):
            if (repo_dir / lic).is_file():
                shutil.copy2(repo_dir / lic, staging / lic)
        upstream_url = f"https://github.com/{source['repo']}/tree/{source['ref']}/{coll['skills_dir']}"
        title = f"{coll.get('title_prefix', 'Awesome Copilot')}: {bucket.replace('-', ' ').title()}"
        (staging / "README.md").write_text(
            f"# {title}\n\n{info['description']}\n\n"
            f"Community skills vendored from [{source['repo']}]({upstream_url}) by `scripts/sync_upstream.py`, "
            f"grouped by name pattern. Published under {source['license']}. Review community skills before "
            "enabling them for your whole organisation. Do not edit these files here: change "
            "`upstream/sources.yaml` and run the sync again.\n\n## Skills\n\n"
            + "\n".join(f"- `{s.name}`" for s in skills)
            + "\n",
            encoding="utf-8",
        )
        clean = {
            "name": name,
            "displayName": title,
            "version": "0.0.0",
            "description": clip(info["description"]),
            "author": {"name": source["publisher"], "url": f"https://github.com/{source['repo']}"},
            "homepage": upstream_url,
            "repository": f"https://github.com/{source['repo']}",
            "license": source["license"],
            "keywords": ["community", coll.get("keyword", "awesome-copilot"), bucket],
        }
        provenance = {
            "source": source["id"],
            "repository": source["repo"],
            "ref": source["ref"],
            "path": coll["skills_dir"],
            "url": upstream_url,
            "publisher": source["publisher"],
            "tier": source["tier"],
            "license": source["license"],
            "upstream_name": f"{coll['skills_dir']}/*",
            "upstream_version": "",
            "removed": [],
            "skipped_files": sorted(skipped),
            "collection_bucket": bucket,
        }
        if duplicates and not entries:
            provenance["skipped_duplicates"] = duplicates
        entries.append(finalize(staging, dest, clean, provenance, coll.get("version", "1.0.0"), info, source))
    if duplicates:
        print(f"    skipped {len(duplicates)} community skills already provided by another plugin")
    return entries


def resolve_dirs(repo_dir: Path, spec: dict) -> list[Path]:
    if "glob" in spec:
        dirs = sorted(p for p in repo_dir.glob(spec["glob"]) if p.is_dir() and not p.name.startswith("."))
        return [d for d in dirs if d.name not in spec.get("skip", [])]
    path = repo_dir / spec.get("path", ".")
    if not path.is_dir():
        raise SyncError(f"{path} does not exist")
    return [path]


# ------------------------------------------------------------------------ commands


def load_sources() -> dict:
    config = yaml.safe_load(SOURCES_FILE.read_text(encoding="utf-8"))
    ids = set()
    for source in config["sources"]:
        for key in ("id", "repo", "ref", "publisher", "tier", "license"):
            if not source.get(key):
                raise SyncError(f"sources.yaml: source {source.get('id', '?')} is missing '{key}'")
        if source["id"] in ids:
            raise SyncError(f"sources.yaml: duplicate id {source['id']}")
        ids.add(source["id"])
        if source["tier"] not in TIERS:
            raise SyncError(f"sources.yaml: {source['id']} tier must be one of {TIERS}")
        if not re.fullmatch(r"[0-9a-f]{40}", str(source["ref"])):
            raise SyncError(f"sources.yaml: {source['id']} ref must be a full 40-character commit SHA")
    return config


def first_party_skill_names() -> set[str]:
    names: set[str] = set()
    if PLUGINS_DIR.is_dir():
        for d in PLUGINS_DIR.iterdir():
            if d.is_dir() and not d.name.startswith(".") and not is_vendored(d):
                names |= skill_names(d / "skills")
    return names


def update_marketplace(entries: list[dict], produced_all: bool) -> None:
    market = json.loads(MARKETPLACE_FILE.read_text(encoding="utf-8"))
    by_name = {e["name"]: e for e in entries}
    def first_party(e: dict) -> bool:
        d = PLUGINS_DIR / e["name"]
        return d.is_dir() and not is_vendored(d)

    kept = [e for e in market["plugins"] if first_party(e)]
    if produced_all:
        vendored = entries
    else:  # partial sync: replace only what was produced, keep the rest in place
        vendored = []
        for e in market["plugins"]:
            if first_party(e):
                continue
            if e["name"] in by_name:
                vendored.append(by_name.pop(e["name"]))
            elif (PLUGINS_DIR / e["name"]).is_dir():
                vendored.append(e)
        vendored.extend(by_name.values())
    first_party_entries = kept
    market["plugins"] = first_party_entries + vendored
    MARKETPLACE_FILE.write_text(json.dumps(market, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def cmd_sync(args: argparse.Namespace) -> int:
    config = load_sources()
    defaults = config.get("defaults", {})
    cache = Path(args.cache).resolve()
    sources = [s for s in config["sources"] if not args.only or s["id"] in args.only]
    if args.only and len(sources) != len(set(args.only)):
        known = {s["id"] for s in config["sources"]}
        print(f"Unknown source id(s): {sorted(set(args.only) - known)}")
        return 2

    entries: list[dict] = []
    taken = first_party_skill_names()
    # Collections (community bundles) go last so they can skip skills vendored by name elsewhere.
    ordered = [s for s in sources if "collection" not in s] + [s for s in sources if "collection" in s]
    if args.only and any("collection" in s for s in ordered):
        for d in PLUGINS_DIR.iterdir():
            if is_vendored(d):
                prov = json.loads((d / PROVENANCE).read_text(encoding="utf-8"))
                if "collection_bucket" not in prov:
                    taken |= skill_names(d / "skills")
    for source in ordered:
        print(f"==> {source['id']} ({source['repo']}@{source['ref'][:12]})")
        repo_dir = checkout(source["repo"], source["ref"], cache, args.offline)
        if "collection" in source:
            produced = vendor_collection(source, repo_dir, defaults, taken)
        else:
            produced = []
            for spec in source["plugins"]:
                for plugin_src in resolve_dirs(repo_dir, spec):
                    produced.append(vendor_plugin(source, spec, repo_dir, plugin_src, defaults))
        for entry in produced:
            if any(e["name"] == entry["name"] for e in entries):
                raise SyncError(f"two sources produce a plugin named '{entry['name']}'; set `name:` in sources.yaml")
            entries.append(entry)
            skills = skill_names(PLUGINS_DIR / entry["name"] / "skills")
            if "collection" not in source:
                taken |= skills
            print(f"    {entry['name']}: {len(skills)} skills")

    produced_names = {e["name"] for e in entries}
    if not args.only:
        for d in sorted(PLUGINS_DIR.iterdir()):
            if is_vendored(d) and d.name not in produced_names:
                print(f"    removing {d.name} (no longer produced by sources.yaml)")
                shutil.rmtree(d)
    update_marketplace(entries, produced_all=not args.only)
    total = sum(len(skill_names(PLUGINS_DIR / e["name"] / "skills")) for e in entries)
    print(f"✓ Vendored {len(entries)} plugins with {total} skills. Next: make validate && make site")
    return 0


def cmd_bump(args: argparse.Namespace) -> int:
    config = load_sources()
    text = SOURCES_FILE.read_text(encoding="utf-8")
    changed = 0
    for source in config["sources"]:
        if args.only and source["id"] not in args.only:
            continue
        head = run("git", "ls-remote", f"https://github.com/{source['repo']}.git", "HEAD").split()[0]
        if head == source["ref"]:
            print(f"  current  {source['id']} {head[:12]}")
            continue
        pattern = re.compile(rf"(id:\s*{re.escape(source['id'])}\s*\n(?:[ \t]+.*\n)*?[ \t]+ref:\s*){source['ref']}")
        text, n = pattern.subn(lambda m: m.group(1) + head, text, count=1)
        if n != 1:
            raise SyncError(f"could not update the ref of {source['id']} in {SOURCES_FILE}")
        changed += 1
        print(f"  bumped   {source['id']} {source['ref'][:12]} -> {head[:12]}")
    SOURCES_FILE.write_text(text, encoding="utf-8")
    print(f"✓ {changed} source(s) moved. Run: python3 scripts/sync_upstream.py sync")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    config = load_sources()
    for s in config["sources"]:
        print(f"{s['id']:<30} {s['tier']:<16} {s['license']:<18} {s['repo']}@{s['ref'][:12]}")
    for item in config.get("link_only", []):
        print(f"{'(link only)':<30} {'':<16} {'':<18} {item['repo']}: {item['reason']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("sync", help="vendor sources at their pinned refs")
    p.add_argument("--only", action="append", help="source id (repeatable)")
    p.add_argument("--cache", default=str(ROOT / ".upstream-cache"), help="where upstream repositories are cloned")
    p.add_argument("--offline", action="store_true", help="use the cache only; never fetch")
    p.set_defaults(func=cmd_sync)
    p = sub.add_parser("bump", help="move pinned refs to the upstream default branch HEAD")
    p.add_argument("--only", action="append", help="source id (repeatable)")
    p.set_defaults(func=cmd_bump)
    p = sub.add_parser("list", help="show configured sources")
    p.set_defaults(func=cmd_list)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except SyncError as exc:
        print(f"✗ {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
