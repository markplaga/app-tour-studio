#!/usr/bin/env bash
# Creates or updates the Mark's Workshop labels on a repo.
# Usage: bash setup-labels.sh markplaga/<repo>   (needs the GitHub CLI, signed in)
set -euo pipefail
repo="${1:?usage: setup-labels.sh owner/repo}"
here="$(cd "$(dirname "$0")" && pwd)"
while IFS=$'\t' read -r name color desc; do
  [ -z "$name" ] && continue
  gh label create "$name" --repo "$repo" --color "$color" --description "$desc" --force
done < "$here/labels.tsv"
echo "Labels ready on $repo"
