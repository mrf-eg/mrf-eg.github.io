#!/usr/bin/env bash
# نشر موقع MRF على GitHub Pages.
# التوكن بيتقرا من ملف برّه المستودع: ~/.mrf-gh-token (أو من GH_TOKEN).
#
# قبل النشر: بيفحص كل ملفات الـAPK في downloads/ (classes.dex + توقيع v2/v3 + zipalign)
#             ولو فيه ملف معطوب بيرفض النشر.
# بعد النشر: بيستنى GitHub Pages ويشغّل فحص الموقع المنشور (tools/audit-site.py).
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

echo "== فحص الـAPKات قبل النشر =="
APKS=$(ls downloads/*.apk 2>/dev/null || true)
if [ -n "$APKS" ]; then
  # shellcheck disable=SC2086
  python3 tools/verify-apk.py $APKS
else
  echo "مفيش APKات في downloads/."
fi

echo "== مزامنة الموقع من المانيفستات (site.json + الكروت + صفحات التفاصيل) =="
python3 tools/sync-site.py

git add -A
if git diff --cached --quiet; then
  echo "مفيش تغييرات."
else
  git -c user.name="MRF" -c user.email="nazor0store@gmail.com" commit -m "$MSG"
fi

REMOTE="https://x-access-token:${TOKEN}@github.com/mrf-eg/mrf-eg.github.io.git"
git push "$REMOTE" HEAD:main

echo "== استنى GitHub Pages (45 ثانية) وبعدها فحص الموقع المنشور =="
sleep 45
python3 tools/audit-site.py

echo "تم النشر. الموقع: https://mrf-eg.github.io/"
