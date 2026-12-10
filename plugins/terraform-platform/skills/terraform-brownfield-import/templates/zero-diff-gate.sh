#!/usr/bin/env bash
# Zero-diff gate for brownfield imports.
# Usage: zero-diff-gate.sh <planfile>
# Fails unless every resource change in the plan is a no-op (import without update).
# Needs: terraform, jq. Run in the stack directory after `terraform plan -out=<planfile>`.
set -euo pipefail

plan="${1:?usage: zero-diff-gate.sh <planfile>}"
json="$(terraform show -json "$plan")"

imports=$(jq '[.resource_changes[]? | select(.change.importing != null)] | length' <<<"$json")
changes=$(jq -r '
  .resource_changes[]?
  | select(.change.actions != ["no-op"] and .change.actions != ["read"])
  | "\(.change.actions | join("/"))\t\(.address)"' <<<"$json")

echo "Resources to import: $imports"

if [[ -n "$changes" ]]; then
  echo "ERROR: The import plan is not zero-diff. Fix the configuration until only no-op imports remain:"
  printf '%s\n' "$changes" | sed 's/^/  /'
  if grep -qE '(^|/)(delete|create)' <<<"$changes"; then
    echo "ERROR: Plan contains create, delete or replace actions: a resource is mis-mapped or missing from the import blocks."
  fi
  exit 1
fi

if [[ "$imports" -eq 0 ]]; then
  echo "WARNING: No imports in this plan. Is this the right plan file?"
fi
echo "Zero-diff gate passed."
