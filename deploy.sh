#!/usr/bin/env bash
# نشر موقع MRF على GitHub Pages.
# التوكن بيتقرا من ملف برّه المستودع: ~/.mrf-gh-token (أو من GH_TOKEN).
set -euo pipefail

cd "$(dirname "$0")"

TOKEN="${GH_TOKEN:-}"
if [ -z "$TOKEN" ] && [ -f "$HOME/.mrf-gh-token" ]; then
  TOKEN="$(tr -d '[:space:]' < "$HOME/.mrf-gh-token")"
fi
if [ -z "$TOKEN" ]; then
  echo "مفيش توكن: حط توكن GitHub في ~/.mrf-gh-token أو في GH_TOKEN" >&2
  exit 1
fi

MSG="${1:-تحديث الموقع}"

git add -A
if git diff --cached --quiet; then
  echo "مفيش تغييرات."
else
  git -c user.name="MRF" -c user.email="nazor0store@gmail.com" commit -m "$MSG"
fi

REMOTE="https://x-access-token:${TOKEN}@github.com/mrf-eg/mrf-eg.github.io.git"
git push "$REMOTE" HEAD:main
echo "تم النشر. الموقع: https://mrf-eg.github.io/"
