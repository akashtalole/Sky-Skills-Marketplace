#!/usr/bin/env bash
# Copy skills from this marketplace into a folder that an agent reads skills from.
#
# Use this when you can't install plugins: the GitHub Copilot coding agent, VS Code
# without agent plugins, or a repository you want to ship skills with. With Claude Code
# or the GitHub Copilot CLI, prefer the plugin marketplace (see README).
#
# Usage:
#   scripts/install-skills.sh --target copilot                      # ~/.copilot/skills
#   scripts/install-skills.sh --target claude --plugin devops-toolkit
#   scripts/install-skills.sh --target repo --dest ../my-service    # ../my-service/.github/skills
#   scripts/install-skills.sh --dest /some/dir --skill code-review --skill adr
#   scripts/install-skills.sh --list
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLUGINS_DIR="$ROOT/plugins"

usage() {
  cat <<'USAGE'
Usage: install-skills.sh [--target copilot|claude|agents|repo] [--dest DIR]
                         [--plugin NAME]... [--skill NAME]... [--force] [--dry-run] [--list]

Targets:
  copilot   ~/.copilot/skills          (GitHub Copilot CLI and coding agent, personal)
  claude    ~/.claude/skills           (Claude Code, personal)
  agents    ~/.agents/skills           (Copilot, VS Code and other Agent Skills tools)
  repo      <DEST>/.github/skills      (commit to a repository; needs --dest)

Options:
  --dest DIR      Install into DIR (or, with --target repo, DIR/.github/skills)
  --plugin NAME   Only skills from this plugin (repeatable)
  --skill NAME    Only this skill (repeatable)
  --force         Replace skills that already exist at the destination
  --dry-run       Show what would be copied without copying
  --list          List available plugins and skills, then exit
USAGE
}

target="" dest="" force=0 dry_run=0 list=0
plugins=() skills=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) target="${2:?--target needs a value}"; shift 2 ;;
    --dest) dest="${2:?--dest needs a value}"; shift 2 ;;
    --plugin) plugins+=("${2:?--plugin needs a value}"); shift 2 ;;
    --skill) skills+=("${2:?--skill needs a value}"); shift 2 ;;
    --force) force=1; shift ;;
    --dry-run) dry_run=1; shift ;;
    --list) list=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ $list -eq 1 ]]; then
  for plugin_dir in "$PLUGINS_DIR"/*/; do
    plugin="$(basename "$plugin_dir")"
    echo "$plugin"
    for skill_dir in "$plugin_dir"skills/*/; do
      [[ -f "$skill_dir/SKILL.md" ]] && echo "  - $(basename "$skill_dir")"
    done
  done
  exit 0
fi

case "$target" in
  copilot) dest="${dest:-$HOME/.copilot/skills}" ;;
  claude) dest="${dest:-$HOME/.claude/skills}" ;;
  agents) dest="${dest:-$HOME/.agents/skills}" ;;
  repo)
    [[ -n "$dest" ]] || { echo "--target repo needs --dest <repository path>" >&2; exit 2; }
    dest="$dest/.github/skills" ;;
  "") [[ -n "$dest" ]] || { echo "Give --target or --dest" >&2; usage >&2; exit 2; } ;;
  *) echo "Unknown target: $target" >&2; exit 2 ;;
esac

contains() {
  local needle="$1"; shift
  local item
  for item in "$@"; do [[ "$item" == "$needle" ]] && return 0; done
  return 1
}

for p in ${plugins[@]+"${plugins[@]}"}; do
  [[ -d "$PLUGINS_DIR/$p/skills" ]] || { echo "No such plugin: $p (see --list)" >&2; exit 1; }
done
for s in ${skills[@]+"${skills[@]}"}; do
  compgen -G "$PLUGINS_DIR/*/skills/$s/SKILL.md" >/dev/null || { echo "No such skill: $s (see --list)" >&2; exit 1; }
done

installed=0 skipped=0
[[ $dry_run -eq 1 ]] || mkdir -p "$dest"

for skill_dir in "$PLUGINS_DIR"/*/skills/*/; do
  skill_dir="${skill_dir%/}"
  [[ -f "$skill_dir/SKILL.md" ]] || continue
  skill="$(basename "$skill_dir")"
  plugin="$(basename "$(dirname "$(dirname "$skill_dir")")")"
  if [[ ${#plugins[@]} -gt 0 ]] && ! contains "$plugin" "${plugins[@]}"; then continue; fi
  if [[ ${#skills[@]} -gt 0 ]] && ! contains "$skill" "${skills[@]}"; then continue; fi

  if [[ -e "$dest/$skill" && $force -eq 0 ]]; then
    echo "skip     $skill (already in $dest; use --force to replace)"
    skipped=$((skipped + 1))
    continue
  fi
  if [[ $dry_run -eq 1 ]]; then
    echo "would copy $plugin/$skill -> $dest/$skill"
  else
    rm -rf "${dest:?}/$skill"
    cp -R "$skill_dir" "$dest/$skill"
    echo "install  $plugin/$skill -> $dest/$skill"
  fi
  installed=$((installed + 1))
done

if [[ $installed -eq 0 && $skipped -eq 0 ]]; then
  echo "No skills matched." >&2
  exit 1
fi
if [[ $dry_run -eq 1 ]]; then
  echo "Dry run: $installed would be installed, $skipped skipped."
else
  echo "Done: $installed installed, $skipped skipped. Restart your agent or reload skills to pick them up."
fi
