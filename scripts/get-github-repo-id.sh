#!/usr/bin/env bash
# Print the numeric ID and node ID of a GitHub repository.
# Usage: scripts/get-github-repo-id.sh [owner/repo]
#   With no argument, uses the `origin` remote of the current git repo.
# Auth (needed for private repos), first match wins:
#   1. GITHUB_TOKEN env var
#   2. `gh auth token` if the GitHub CLI is installed and signed in
#   3. none (public repos only)
set -euo pipefail

repo="${1:-}"
if [[ -z "$repo" ]]; then
  url="$(git remote get-url origin 2>/dev/null || true)"
  [[ -n "$url" ]] || { echo "No argument given and no git origin remote found." >&2; exit 1; }
  repo="$(sed -E 's#^(git@github\.com:|https://github\.com/)##; s#\.git$##' <<<"$url")"
fi
[[ "$repo" =~ ^[^/]+/[^/]+$ ]] || { echo "Expected owner/repo, got: $repo" >&2; exit 1; }

token="${GITHUB_TOKEN:-}"
if [[ -z "$token" ]] && command -v gh >/dev/null 2>&1; then
  token="$(gh auth token 2>/dev/null || true)"
fi

args=(-sS -w '\n%{http_code}' -H 'Accept: application/vnd.github+json')
[[ -n "$token" ]] && args+=(-H "Authorization: Bearer $token")

resp="$(curl "${args[@]}" "https://api.github.com/repos/$repo")"
code="${resp##*$'\n'}"
body="${resp%$'\n'*}"

if [[ "$code" != "200" ]]; then
  echo "GitHub API returned HTTP $code for $repo." >&2
  if [[ "$code" == "404" && -z "$token" ]]; then
    echo "A 404 without a token usually means a private repo: set GITHUB_TOKEN or run 'gh auth login'." >&2
  fi
  exit 1
fi

python3 -c '
import json, sys
d = json.load(sys.stdin)
print(f"repo:    {d[\"full_name\"]}")
print(f"id:      {d[\"id\"]}")
print(f"node_id: {d[\"node_id\"]}")
' <<<"$body"
