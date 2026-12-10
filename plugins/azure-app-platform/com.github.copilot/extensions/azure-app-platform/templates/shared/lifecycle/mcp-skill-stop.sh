#!/usr/bin/env bash
set -u

RUN_DIR=""
TARGET_NAME=""
PS_COMMAND="${APP_PLATFORM_PS_COMMAND:-ps}"
PGREP_COMMAND="${APP_PLATFORM_PGREP_COMMAND:-pgrep}"
KILL_COMMAND="${APP_PLATFORM_KILL_COMMAND:-kill}"
SLEEP_COMMAND="${APP_PLATFORM_SLEEP_COMMAND:-sleep}"

while (($#)); do
  case "$1" in
    --run-dir)
      RUN_DIR="${2:-}"
      shift
      ;;
    --name)
      TARGET_NAME="${2:-}"
      shift
      ;;
    --help|-h)
      echo "Usage: mcp-skill-stop.sh --run-dir <dir> [--name <name>]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 2
      ;;
  esac
  shift
done

if [[ -z "$RUN_DIR" ]]; then
  echo "Missing --run-dir for mcp-skill-stop.sh." >&2
  exit 2
fi

STATE_FILE="$RUN_DIR/processes.posix.tsv"
NEXT_STATE="$STATE_FILE.mcp.$$"

[[ -f "$STATE_FILE" ]] || exit 0

process_started_at() {
  "$PS_COMMAND" -p "$1" -o lstart= 2>/dev/null | sed 's/^[[:space:]]*//;s/[[:space:]]*$//'
}

parent_pid() {
  "$PS_COMMAND" -p "$1" -o ppid= 2>/dev/null | tr -d '[:space:]'
}

is_protected_pid() {
  local candidate="$1" current="$$" parent
  [[ "$candidate" =~ ^[0-9]+$ ]] && ((candidate > 1)) || return 0
  while [[ "$current" =~ ^[0-9]+$ ]] && ((current > 1)); do
    [[ "$candidate" == "$current" ]] && return 0
    parent="$(parent_pid "$current")"
    [[ "$parent" =~ ^[0-9]+$ ]] && [[ "$parent" != "$current" ]] || break
    current="$parent"
  done
  return 1
}

process_matches() {
  local current="" state=""
  state="$("$PS_COMMAND" -p "$1" -o state= 2>/dev/null | tr -d '[:space:]')" || return 1
  [[ -n "$state" && "$state" != Z* ]] || return 1
  current="$(process_started_at "$1")"
  [[ -n "$current" && "$current" == "$2" ]]
}

process_pgid() {
  "$PS_COMMAND" -p "$1" -o pgid= 2>/dev/null | tr -d '[:space:]'
}

pgid_has_live_members() {
  local target_pgid="$1"
  {
    "$PS_COMMAND" -A -o pid=,pgid=,state= 2>/dev/null ||
      "$PS_COMMAND" -axo pid=,pgid=,state= 2>/dev/null ||
      true
  } | awk -v pgid="$target_pgid" '$2 == pgid && $3 !~ /^Z/ { found = 1; exit } END { exit(found ? 0 : 1) }'
}

stop_process_group() {
  local pid="$1" expected_start="$2" resent_after_leader_exit=0
  process_matches "$pid" "$expected_start" || return 0

  "$KILL_COMMAND" -TERM -- -"$pid" 2>/dev/null ||
    "$KILL_COMMAND" -TERM -"$pid" 2>/dev/null ||
    "$KILL_COMMAND" -TERM "$pid" 2>/dev/null ||
    true

  for _ in {1..25}; do
    if ! process_matches "$pid" "$expected_start"; then
      if ! pgid_has_live_members "$pid"; then
        return 0
      fi
      if ((resent_after_leader_exit == 0)); then
        resent_after_leader_exit=1
        "$KILL_COMMAND" -TERM -- -"$pid" 2>/dev/null ||
          "$KILL_COMMAND" -TERM -"$pid" 2>/dev/null ||
          true
      fi
    fi
    "$SLEEP_COMMAND" 0.1
  done

  "$KILL_COMMAND" -KILL -- -"$pid" 2>/dev/null ||
    "$KILL_COMMAND" -KILL -"$pid" 2>/dev/null ||
    "$KILL_COMMAND" -KILL "$pid" 2>/dev/null ||
    true

  for _ in {1..10}; do
    if ! process_matches "$pid" "$expected_start" && ! pgid_has_live_members "$pid"; then
      return 0
    fi
    "$SLEEP_COMMAND" 0.1
  done

  ! process_matches "$pid" "$expected_start" && ! pgid_has_live_members "$pid"
}

collect_descendants() {
  local parent="$1" child child_start
  while read -r child; do
    [[ "$child" =~ ^[0-9]+$ ]] || continue
    child_start="$(process_started_at "$child")"
    [[ -n "$child_start" ]] || continue
    printf '%s\t%s\n' "$child" "$child_start"
    collect_descendants "$child"
  done < <("$PGREP_COMMAND" -P "$parent" 2>/dev/null || true)
}

has_protected_descendant() {
  local snapshot="$1" d_pid d_start
  while IFS=$'\t' read -r d_pid d_start; do
    [[ "$d_pid" =~ ^[0-9]+$ ]] || continue
    if is_protected_pid "$d_pid"; then
      echo "Refusing to stop protected descendant PID $d_pid." >&2
      return 0
    fi
  done <<<"$snapshot"
  return 1
}

any_descendant_matches() {
  local snapshot="$1" d_pid d_start
  while IFS=$'\t' read -r d_pid d_start; do
    [[ "$d_pid" =~ ^[0-9]+$ ]] || continue
    process_matches "$d_pid" "$d_start" && return 0
  done <<<"$snapshot"
  return 1
}

signal_matching_descendants() {
  local sig="$1" snapshot="$2" d_pid d_start
  while IFS=$'\t' read -r d_pid d_start; do
    [[ "$d_pid" =~ ^[0-9]+$ ]] || continue
    is_protected_pid "$d_pid" && continue
    process_matches "$d_pid" "$d_start" || continue
    "$KILL_COMMAND" "$sig" "$d_pid" 2>/dev/null || true
  done <<<"$snapshot"
}

kill_tree() {
  local pid="$1" expected_start="$2" children="" extra_children="" combined=""
  process_matches "$pid" "$expected_start" || return 0

  children="$(collect_descendants "$pid")"
  has_protected_descendant "$children" && return 1

  # Signal the parent func supervisor FIRST so it does not spawn replacement workers.
  "$KILL_COMMAND" -TERM "$pid" 2>/dev/null || true

  extra_children="$(collect_descendants "$pid")"
  has_protected_descendant "$extra_children" && return 1
  combined="$(printf '%s\n%s\n' "$children" "$extra_children" | awk -F'\t' 'NF >= 2 && !seen[$1]++')"
  signal_matching_descendants -TERM "$combined"

  for _ in {1..25}; do
    process_matches "$pid" "$expected_start" || break
    "$SLEEP_COMMAND" 0.1
  done
  if process_matches "$pid" "$expected_start"; then
    extra_children="$(collect_descendants "$pid")"
    has_protected_descendant "$extra_children" && return 1
    combined="$(printf '%s\n%s\n' "$combined" "$extra_children" | awk -F'\t' 'NF >= 2 && !seen[$1]++')"
    "$KILL_COMMAND" -KILL "$pid" 2>/dev/null || true
    for _ in {1..10}; do
      process_matches "$pid" "$expected_start" || break
      "$SLEEP_COMMAND" 0.1
    done
  fi

  if any_descendant_matches "$combined"; then
    signal_matching_descendants -TERM "$combined"
    for _ in {1..15}; do
      any_descendant_matches "$combined" || break
      "$SLEEP_COMMAND" 0.1
    done
  fi
  if any_descendant_matches "$combined"; then
    signal_matching_descendants -KILL "$combined"
    for _ in {1..10}; do
      any_descendant_matches "$combined" || break
      "$SLEEP_COMMAND" 0.1
    done
  fi

  ! process_matches "$pid" "$expected_start" && ! any_descendant_matches "$combined"
}

stop_skill_entry() {
  local pid="$1" expected_start="$2" caller_pgid="" target_pgid=""
  process_matches "$pid" "$expected_start" || return 0

  caller_pgid="$(process_pgid "$$")"
  target_pgid="$(process_pgid "$pid")"
  if [[ -n "$target_pgid" && "$target_pgid" == "$pid" && "$target_pgid" != "$caller_pgid" ]]; then
    stop_process_group "$pid" "$expected_start"
    return $?
  fi

  kill_tree "$pid" "$expected_start"
}

trap 'rm -f "$NEXT_STATE"' EXIT
: >"$NEXT_STATE" || exit 1
failures=0

while IFS=$'\t' read -r name port pid started_at; do
  [[ -n "${name}${port}${pid}${started_at}" ]] || continue
  if [[ -n "$TARGET_NAME" && "$name" != "$TARGET_NAME" ]]; then
    printf '%s\t%s\t%s\t%s\n' "$name" "$port" "$pid" "$started_at" >>"$NEXT_STATE"
    continue
  fi
  if [[ ! "$pid" =~ ^[0-9]+$ ]] || ((10#$pid <= 1)); then
    printf '%s\t%s\t%s\t%s\n' "$name" "$port" "$pid" "$started_at" >>"$NEXT_STATE"
    echo "[$name] invalid tracked PID '$pid'." >&2
    failures=1
    continue
  fi
  current_start="$(process_started_at "$pid")"
  [[ -n "$current_start" ]] || continue
  if [[ -z "$started_at" ]]; then
    printf '%s\t%s\t%s\t\n' "$name" "$port" "$pid" >>"$NEXT_STATE"
    echo "[$name] PID $pid has no recorded start identity." >&2
    failures=1
    continue
  fi
  if [[ "$current_start" != "$started_at" ]]; then
    continue
  fi
  if is_protected_pid "$pid"; then
    printf '%s\t%s\t%s\t%s\n' "$name" "$port" "$pid" "$started_at" >>"$NEXT_STATE"
    echo "[$name] refusing to stop ancestor PID $pid." >&2
    failures=1
    continue
  fi
  if ! stop_skill_entry "$pid" "$started_at"; then
    printf '%s\t%s\t%s\t%s\n' "$name" "$port" "$pid" "$started_at" >>"$NEXT_STATE"
    echo "[$name] failed to stop PID $pid." >&2
    failures=1
  fi
done <"$STATE_FILE"

if [[ -s "$NEXT_STATE" ]]; then
  mv "$NEXT_STATE" "$STATE_FILE"
else
  rm -f "$STATE_FILE" "$NEXT_STATE"
fi
trap - EXIT
exit "$failures"
