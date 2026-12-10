#!/usr/bin/env bash
# Copy skills from this marketplace into a folder that an agent reads skills from.
#
# Use this when you can't install plugins: the GitHub Copilot coding agent, VS Code
# without agent plugins, or a repository you want to ship skills with. With Claude Code
# or the GitHub Copilot CLI, prefer the plugin marketplace (see README): plugins keep
# skills namespaced by plugin and also bring their MCP servers.
#
# Usage:
#   scripts/install-skills.sh --target copilot                       # ~/.copilot/skills
#   scripts/install-skills.sh --target claude --plugin devops-toolkit
#   scripts/install-skills.sh --target repo --dest ../svc --persona devops
#   scripts/install-skills.sh --target agents --tier first-party
#   scripts/install-skills.sh --target claude --scenario azure-landing-zone
#   scripts/install-skills.sh --target copilot --approach low-code
#   scripts/install-skills.sh --target copilot --stage test --track low-code
#   scripts/install-skills.sh --target agents --skill azure:azure-deploy
#   scripts/install-skills.sh --dest /some/dir --skill code-review --skill adr
#   scripts/install-skills.sh --list
#
# Skill folders are flat, so two plugins can ship a skill with the same name. Plugins are
# processed in marketplace order (first-party first) and the first copy wins; later ones
# are reported and skipped. Use --plugin to choose a specific one.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLUGINS_DIR="$ROOT/plugins"
MARKETPLACE="$ROOT/.claude-plugin/marketplace.json"
TAXONOMY="$ROOT/catalog.yml"
SCENARIOS="$ROOT/scenarios.yml"
SDLC="$ROOT/sdlc.yml"

usage() {
  cat <<'USAGE'
Usage: install-skills.sh [--target copilot|claude|agents|repo] [--dest DIR]
                         [--plugin NAME]... [--persona ID]... [--scenario ID]...
                         [--approach low-code|pro-code|fusion]...
                         [--stage ID]... [--track ID]... [--tier TIER]...
                         [--skill NAME|PLUGIN:SKILL]... [--force] [--dry-run] [--list]

Targets:
  copilot   ~/.copilot/skills          (GitHub Copilot CLI and coding agent, personal)
  claude    ~/.claude/skills           (Claude Code, personal)
  agents    ~/.agents/skills           (Copilot, VS Code and other Agent Skills tools)
  repo      <DEST>/.github/skills      (commit to a repository; needs --dest)

Options:
  --dest DIR      Install into DIR (or, with --target repo, DIR/.github/skills)
  --plugin NAME   Only skills from this plugin (repeatable)
  --persona ID    Only plugins in this persona kit from catalog.yml, e.g. devops,
                  security, developer, lowcode, architect, data (repeatable)
  --scenario ID   Only the skills an end-to-end scenario in scenarios.yml uses, e.g.
                  azure-landing-zone, helpdesk-agent (repeatable)
  --approach ID   The skills of every scenario built this way: low-code, pro-code
                  or fusion (repeatable). A skill name two plugins share is installed
                  once; use --scenario for one scenario's complete kit
  --stage ID      Only the skills sdlc.yml maps to this app lifecycle stage: plan,
                  design, build, test, secure, release, operate, optimise, or all
                  (repeatable; combine with --track)
  --track ID      Only the skills sdlc.yml maps to this app track: pro-code,
                  low-code, agents, data, platform, or all (repeatable)
  --tier TIER     Only plugins of this trust tier: first-party, vendor-official,
                  community (repeatable)
  --skill NAME    Only this skill (repeatable). Give PLUGIN:SKILL, e.g.
                  azure:azure-deploy, to add exactly that skill to the selection
  --force         Replace skills that already exist at the destination
  --dry-run       Show what would be copied without copying
  --list          List plugins (with tier) and skills, then exit
USAGE
}

target="" dest="" force=0 dry_run=0 list=0
plugins=() personas=() scenarios=() approaches=() stages=() tracks=() tiers=() skills=()
skill_refs=()       # PLUGIN:SKILL values given to --skill
pairs=" "           # "plugin:skill" pairs to install, space-delimited

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) target="${2:?--target needs a value}"; shift 2 ;;
    --dest) dest="${2:?--dest needs a value}"; shift 2 ;;
    --plugin) plugins+=("${2:?--plugin needs a value}"); shift 2 ;;
    --persona) personas+=("${2:?--persona needs a value}"); shift 2 ;;
    --scenario) scenarios+=("${2:?--scenario needs a value}"); shift 2 ;;
    --approach) approaches+=("${2:?--approach needs a value}"); shift 2 ;;
    --stage) stages+=("${2:?--stage needs a value}"); shift 2 ;;
    --track) tracks+=("${2:?--track needs a value}"); shift 2 ;;
    --tier) tiers+=("${2:?--tier needs a value}"); shift 2 ;;
    --skill)
      value="${2:?--skill needs a value}"
      if [[ "$value" == *:* ]]; then skill_refs+=("$value"); else skills+=("$value"); fi
      shift 2 ;;
    --force) force=1; shift ;;
    --dry-run) dry_run=1; shift ;;
    --list) list=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done

contains() {
  local needle="$1"; shift
  local item
  for item in "$@"; do [[ "$item" == "$needle" ]] && return 0; done
  return 1
}

# Plugins in marketplace order, so first-party plugins come first.
ordered_plugins() {
  grep -o '"source": *"\./plugins/[^"]*"' "$MARKETPLACE" | sed -e 's#.*\./plugins/##' -e 's#"$##'
}

plugin_tier() {
  local file="$PLUGINS_DIR/$1/.upstream.json"
  if [[ -f "$file" ]]; then
    sed -n 's/.*"tier": *"\([^"]*\)".*/\1/p' "$file" | head -n 1
  else
    echo "first-party"
  fi
}

# Plugin names (plugins and mcp lists) for one persona id in catalog.yml.
persona_plugins() {
  awk -v want="$1" '
    /^personas:/ { in_personas = 1; next }
    in_personas && /^[^ #]/ { in_personas = 0 }
    !in_personas { next }
    /^  - id: / { id = $3; gsub(/["'\'']/, "", id); list = 0; next }
    /^    (plugins|mcp):/ { list = (id == want); next }
    /^    [a-z]/ { list = 0; next }
    list && /^      - / { name = $2; gsub(/["'\'']/, "", name); print name }
  ' "$TAXONOMY"
}

# "plugin:skill" references of one scenario id in scenarios.yml.
scenario_skills() {
  awk -v want="$1" '
    /^scenarios:/ { in_scenarios = 1; next }
    in_scenarios && /^[^ #]/ { in_scenarios = 0 }
    !in_scenarios { next }
    /^  - id: / { id = $3; gsub(/["'\'']/, "", id); next }
    id == want && /^ +skill: / { ref = $2; gsub(/["'\'']/, "", ref); print ref }
  ' "$SCENARIOS"
}

# Scenario ids in scenarios.yml built with one approach (low-code, pro-code or fusion).
approach_scenarios() {
  awk -v want="$1" '
    /^scenarios:/ { in_scenarios = 1; next }
    in_scenarios && /^[^ #]/ { in_scenarios = 0 }
    !in_scenarios { next }
    /^  - id: / { id = $3; gsub(/["'\'']/, "", id); next }
    /^    approach: / { a = $2; gsub(/["'\'']/, "", a); if (a == want) print id }
  ' "$SCENARIOS"
}

# Stage or track ids defined in sdlc.yml ($1 is "stages" or "tracks").
sdlc_ids() {
  awk -v want="$1" '
    /^[a-z]+:/ { section = $1; sub(/:$/, "", section); next }
    section == want && /^  - id: / { id = $3; gsub(/["'\'']/, "", id); print id }
  ' "$SDLC"
}

# "plugin:skill" references sdlc.yml maps to the given stages and tracks
# (space-separated id lists; an empty list means every stage or track).
sdlc_skills() {
  awk -v stages=" $1 " -v tracks=" $2 " '
    /^stages:/ { in_stages = 1; next }
    in_stages && /^[^ #]/ { in_stages = 0 }
    !in_stages { next }
    /^  - id: / { stage = $3; gsub(/["'\'']/, "", stage); in_tracks = 0; track = ""; next }
    /^    tracks:/ { in_tracks = 1; next }
    /^    [a-z]/ { in_tracks = 0; next }
    in_tracks && /^      [a-z0-9-]+:[ \t]*$/ { track = $1; sub(/:$/, "", track); next }
    in_tracks && track != "" && /^        - skill: / {
      ref = $3; gsub(/["'\'']/, "", ref)
      if ((stages == "  " || index(stages, " " stage " ")) && (tracks == "  " || index(tracks, " " track " "))) print ref
    }
  ' "$SDLC"
}

if [[ $list -eq 1 ]]; then
  while read -r plugin; do
    [[ -d "$PLUGINS_DIR/$plugin" ]] || continue
    echo "$plugin  [$(plugin_tier "$plugin")]"
    for skill_dir in "$PLUGINS_DIR/$plugin"/skills/*/; do
      [[ -f "$skill_dir/SKILL.md" ]] && echo "  - $(basename "$skill_dir")"
    done
  done < <(ordered_plugins)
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

for p in ${plugins[@]+"${plugins[@]}"}; do
  [[ -d "$PLUGINS_DIR/$p/skills" ]] || { echo "No such plugin: $p (see --list)" >&2; exit 1; }
done
for t in ${tiers[@]+"${tiers[@]}"}; do
  contains "$t" first-party vendor-official community || { echo "Unknown tier: $t" >&2; exit 2; }
done
for id in ${personas[@]+"${personas[@]}"}; do
  members="$(persona_plugins "$id")"
  [[ -n "$members" ]] || { echo "No such persona: $id (see catalog.yml)" >&2; exit 1; }
  while read -r p; do plugins+=("$p"); done <<< "$members"
done
for a in ${approaches[@]+"${approaches[@]}"}; do
  contains "$a" low-code pro-code fusion || { echo "Unknown approach: $a (use low-code, pro-code or fusion)" >&2; exit 2; }
  ids="$(approach_scenarios "$a")"
  [[ -n "$ids" ]] || { echo "No scenario in scenarios.yml uses the $a approach" >&2; exit 1; }
  while read -r id; do scenarios+=("$id"); done <<< "$ids"
done
for id in ${scenarios[@]+"${scenarios[@]}"}; do
  refs="$(scenario_skills "$id")"
  [[ -n "$refs" ]] || { echo "No such scenario: $id (see scenarios.yml)" >&2; exit 1; }
  while read -r ref; do pairs="$pairs$ref "; done <<< "$refs"
done
if [[ ${#stages[@]} -gt 0 || ${#tracks[@]} -gt 0 ]]; then
  [[ -f "$SDLC" ]] || { echo "sdlc.yml not found" >&2; exit 1; }
  want_stages="" want_tracks=""
  for id in ${stages[@]+"${stages[@]}"}; do
    [[ "$id" == all ]] && { want_stages=""; break; }
    contains "$id" $(sdlc_ids stages) || { echo "No such stage: $id (see sdlc.yml)" >&2; exit 1; }
    want_stages="$want_stages $id"
  done
  for id in ${tracks[@]+"${tracks[@]}"}; do
    [[ "$id" == all ]] && { want_tracks=""; break; }
    contains "$id" $(sdlc_ids tracks) || { echo "No such track: $id (see sdlc.yml)" >&2; exit 1; }
    want_tracks="$want_tracks $id"
  done
  found="$(sdlc_skills "${want_stages# }" "${want_tracks# }")"
  [[ -n "$found" ]] || { echo "sdlc.yml maps no skills to that stage and track" >&2; exit 1; }
  while read -r ref; do pairs="$pairs$ref "; done <<< "$found"
fi
for ref in ${skill_refs[@]+"${skill_refs[@]}"}; do
  [[ -f "$PLUGINS_DIR/${ref%%:*}/skills/${ref#*:}/SKILL.md" ]] || { echo "No such skill: $ref (see --list)" >&2; exit 1; }
  pairs="$pairs$ref "
done
for s in ${skills[@]+"${skills[@]}"}; do
  compgen -G "$PLUGINS_DIR/*/skills/$s/SKILL.md" >/dev/null || { echo "No such skill: $s (see --list)" >&2; exit 1; }
done

installed=0 skipped=0 duplicates=0
seen=" "            # skill names handled in this run, space-delimited (bash 3.2 compatible)
seen_from=""        # "skill=plugin" lines, to name the winner of a duplicate
[[ $dry_run -eq 1 ]] || mkdir -p "$dest"

while read -r plugin; do
  [[ -d "$PLUGINS_DIR/$plugin/skills" ]] || continue
  if [[ ${#plugins[@]} -gt 0 ]] && ! contains "$plugin" "${plugins[@]}"; then continue; fi
  if [[ ${#tiers[@]} -gt 0 ]] && ! contains "$(plugin_tier "$plugin")" "${tiers[@]}"; then continue; fi

  for skill_dir in "$PLUGINS_DIR/$plugin"/skills/*/; do
    skill_dir="${skill_dir%/}"
    [[ -f "$skill_dir/SKILL.md" ]] || continue
    skill="$(basename "$skill_dir")"
    if [[ ${#skills[@]} -gt 0 ]] && ! contains "$skill" "${skills[@]}"; then continue; fi
    if [[ "$pairs" != " " && "$pairs" != *" $plugin:$skill "* ]]; then continue; fi

    if [[ "$seen" == *" $skill "* ]]; then
      winner="$(printf '%s\n' "$seen_from" | sed -n "s/^$skill=//p" | head -n 1)"
      echo "dup      $plugin/$skill (kept $winner/$skill; use --plugin $plugin to pick this one)"
      duplicates=$((duplicates + 1))
      continue
    fi
    seen="$seen$skill "
    seen_from="$seen_from$skill=$plugin"$'\n'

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
done < <(ordered_plugins)

if [[ $installed -eq 0 && $skipped -eq 0 ]]; then
  echo "No skills matched." >&2
  exit 1
fi
summary="$installed installed, $skipped skipped, $duplicates duplicate name(s) left out"
if [[ $dry_run -eq 1 ]]; then
  echo "Dry run: $summary."
else
  echo "Done: $summary. Restart your agent or reload skills to pick them up."
fi
