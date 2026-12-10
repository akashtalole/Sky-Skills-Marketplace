#!/usr/bin/env bash
# Read-only audit of branch policies on the default branch of every repository in a project.
# Usage: audit-policies.sh <org-url> <project>
#   e.g. audit-policies.sh https://dev.azure.com/contoso Payments
# Needs: az CLI with the azure-devops extension, jq; sign in with `az login` (no PAT needed).
set -euo pipefail

org="${1:?usage: audit-policies.sh <org-url> <project>}"
project="${2:?usage: audit-policies.sh <org-url> <project>}"

# Policy type display names as Azure Repos reports them.
required=(
  "Minimum number of reviewers"
  "Build"
  "Comment requirements"
  "Work item linking"
  "Require a merge strategy"
)

printf 'repository\tdefault_branch\tstatus\tmissing_or_non_blocking\n'

az repos list --org "$org" --project "$project" -o json |
  jq -r '.[] | select(.isDisabled != true) | [.id, .name, (.defaultBranch // "")] | @tsv' |
  while IFS=$'\t' read -r id name branch; do
    if [[ -z "$branch" ]]; then
      printf '%s\t-\tEMPTY\tno default branch\n' "$name"
      continue
    fi
    policies=$(az repos policy list --org "$org" --project "$project" \
      --repository-id "$id" --branch "$branch" -o json)
    gaps=()
    for p in "${required[@]}"; do
      state=$(jq -r --arg p "$p" '
        [.[] | select(.type.displayName == $p and .isEnabled == true)]
        | if length == 0 then "missing" elif any(.isBlocking == true) then "ok" else "non-blocking" end' <<<"$policies")
      [[ "$state" != "ok" ]] && gaps+=("$p ($state)")
    done
    reviewers=$(jq -r '[.[] | select(.type.displayName == "Minimum number of reviewers") | .settings.minimumApproverCount] | max // 0' <<<"$policies")
    if (( reviewers > 0 && reviewers < 2 )); then gaps+=("only $reviewers reviewer"); fi
    if (( ${#gaps[@]} == 0 )); then
      printf '%s\t%s\tOK\t-\n' "$name" "$branch"
    else
      printf '%s\t%s\tGAPS\t%s\n' "$name" "$branch" "$(IFS='; '; echo "${gaps[*]}")"
    fi
  done
