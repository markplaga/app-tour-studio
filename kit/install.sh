#!/usr/bin/env bash
# Copies the Mark's Workshop suggestion kit into an app's repo.
# Usage: bash kit/install.sh /path/to/app-repo owner/repo [tour-url]
# Then: review the diff, add the <script> line it prints, and push only with Mark's OK.
set -euo pipefail
app="${1:?usage: install.sh /path/to/app-repo owner/repo [tour-url]}"
slug="${2:?usage: install.sh /path/to/app-repo owner/repo [tour-url]}"
tour="${3:-}"
kit="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$app/.github/ISSUE_TEMPLATE"
for f in "$kit"/.github/ISSUE_TEMPLATE/*.yml; do
  sed "s#OWNER/REPO#$slug#g" "$f" > "$app/.github/ISSUE_TEMPLATE/$(basename "$f")"
done
[ -f "$app/CONTRIBUTING.md" ] || cp "$kit/CONTRIBUTING.md" "$app/CONTRIBUTING.md"
cp "$kit/workshop-menu.js" "$app/workshop-menu.js"
sed "s#OWNER/REPO#$slug#g" "$kit/README-section.md" > "$app/.workshop-readme-section.md"
echo "Kit copied into $app"
echo "1. Append .workshop-readme-section.md to the README, then delete it."
echo "2. Add this line before </body>:"
if [ -n "$tour" ]; then
  echo "   <script src=\"workshop-menu.js\" data-repo=\"$slug\" data-tour=\"$tour\"></script>"
else
  echo "   <script src=\"workshop-menu.js\" data-repo=\"$slug\"></script>"
fi
echo "3. Labels: bash $kit/setup-labels.sh $slug"
echo "4. Turn on Discussions: https://github.com/$slug/settings (Features > Discussions)"
