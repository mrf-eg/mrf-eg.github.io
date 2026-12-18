#!/usr/bin/env python3
"""فحص الموقع المنشور بعد كل نشر.

يتأكد من:
  - كل صفحة وملف على الموقع بيرجع 200 (مفيش لينك مكسور).
  - كل ملف APK موجود، وبيرجع 200، وفيه classes.dex غير فاضي.
  - كل ملف تحديث JSON بيتفسّر، وبيشاور على APK موجود، والحجم والبصمة مطابقين للملف المنشور.
  - كل تطبيق في site.json: الصفحة والأيقونة وملف التحديث والـAPK كلهم شغالين.

الاستخدام:
    python3 tools/audit-site.py [https://mrf-eg.github.io]

الخروج: 0 لو كله سليم، 1 لو فيه أي مشكلة.
"""
import hashlib
import io
import json
import re
import sys
import urllib.error
import urllib.request
import zipfile

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "https://mrf-eg.github.io"
PAGES = ["/", "/apps/", "/apps/mrf-pdf.html", "/apps/mrf-business.html", "/apps/mrf-audio.html", "/about.html", "/404.html"]
MANIFESTS = ["mrf-pdf", "mrf-business", "mrf-audio"]


def get(path, timeout=40):
    url = path if path.startswith("http") else BASE + path
    req = urllib.request.Request(url, headers={"User-Agent": "mrf-audit"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(), r.headers.get("content-type", "")
    except urllib.error.HTTPError as e:
        return e.code, b"", ""
    except Exception as e:  # noqa: BLE001
        return 0, str(e).encode(), ""


def dex_count(data):
    if data[:2] != b"PK":
        return -1
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except Exception:  # noqa: BLE001
        return -1
    return sum(1 for n in z.namelist() if re.match(r"classes\d*\.dex$", n))


def main():
    problems = []

    print("--- الصفحات ---")
    links = set()
    for p in PAGES:
        st, body, _ = get(p)
        print(f"{st}  {len(body):>8}  {p}")
        if st != 200:
            problems.append(f"صفحة مش شغالة: {p}")
        else:
            for m in re.findall(r'(?:href|src)="(/[^"#?]*)"', body.decode("utf-8", "ignore")):
                links.add(m)

    print("\n--- اللينكات والأصول ---")
    for l in sorted(links):
        st, body, _ = get(l)
        print(f"{st}  {len(body):>8}  {l}")
        if st != 200:
            problems.append(f"لينك مكسور: {l}")

    print("\n--- ملفات APK ---")
    for a in sorted(l for l in links if l.endswith(".apk")):
        st, body, _ = get(a)
        dex = dex_count(body)
        print(f"{st}  {len(body):>8}  dex={dex}  {a}")
        if st != 200 or dex < 1:
            problems.append(f"APK ناقص أو معطوب: {a}")

    print("\n--- ملفات التحديث ---")
    for mid in MANIFESTS:
        st, body, _ = get(f"/apps/{mid}.json")
        if st != 200:
            print(f"{st}  /apps/{mid}.json")
            problems.append(f"ملف تحديث مش شغال: {mid}")
            continue
        d = json.loads(body)
        ast, abody, _ = get(d["apkUrl"])
        sha_ok = hashlib.sha256(abody).hexdigest() == d["sha256"]
        size_ok = len(abody) == d["apkSizeBytes"]
        dex = dex_count(abody)
        det_st, _, _ = get(d["detailsUrl"])
        print(f"{mid}: v{d['versionCode']}/{d['versionName']}  apk={ast}  size_match={size_ok}  sha_match={sha_ok}  dex={dex}  details={det_st}")
        if not (ast == 200 and sha_ok and size_ok and dex >= 1 and det_st == 200):
            problems.append(f"ملف التحديث {mid} مش متطابق مع الملف المنشور")

    print("\n--- site.json ---")
    st, body, _ = get("/site.json")
    if st != 200:
        problems.append("site.json مش شغال")
    else:
        for a in json.loads(body)["apps"]:
            res = {k: get(a[k])[0] for k in ("apk", "path", "icon", "manifest")}
            print(f"{a['id']}: {res}")
            if any(v != 200 for v in res.values()):
                problems.append(f"تطبيق ناقص في site.json: {a['id']}")

    print()
    if problems:
        print("مشاكل:")
        for p in problems:
            print(" -", p)
        return 1
    print("الموقع كله سليم: مفيش لينك مكسور ولا ملف ناقص.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
