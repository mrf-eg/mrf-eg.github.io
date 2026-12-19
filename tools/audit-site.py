#!/usr/bin/env python3
"""فحص الموقع المنشور بعد كل نشر.

يتأكد من:
  - كل صفحة وملف على الموقع بيرجع 200 (مفيش لينك مكسور).
  - كل ملف APK موجود، وبيرجع 200، وفيه classes.dex غير فاضي.
  - كل ملف تحديث JSON بيتفسّر، وبيشاور على APK موجود، والحجم والبصمة مطابقين للملف المنشور.
  - كل تطبيق في site.json: الصفحة والأيقونة وملف التحديث والـAPK كلهم شغالين.
  - كل لينك تحميل على الصفحات (حتى اللي على GitHub Releases) بيرجع 200.
  - الصفحة والكروت بتعرضوا نفس آخر إصدار اللي في site.json.
  - site.json نفسه مش ورا أحدث release فعلي على GitHub لأي تطبيق.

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


def head_status(url):
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "mrf-audit"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:  # noqa: BLE001
        return 0


def check_downloads():
    """كل لينكات الـAPK اللي على الصفحات (حتى اللي برّه الموقع) بترجع 200،
    وكل صفحة وكارت بيعرضوا آخر إصدار اللي في site.json."""
    problems = []
    st, body, _ = get("/site.json")
    if st != 200:
        return ["site.json مش شغال — مش قادر أتحقق من لينكات التحميل"]
    site = json.loads(body)
    pages = ["/", "/apps/"] + [a["path"] for a in site["apps"]]
    for path in dict.fromkeys(pages):
        pst, pbody, _ = get(path)
        if pst != 200:
            continue
        html = pbody.decode("utf-8", "ignore")
        for h in sorted(set(re.findall(r'href="([^"]+\.apk)"', html))):
            url = h if h.startswith("http") else BASE + h
            code = head_status(url)
            print(f"{code}  HEAD  {h}  (في {path})")
            if code != 200:
                problems.append(f"لينك تحميل مش شغال: {h} في {path} (HTTP {code})")
    for a in site["apps"]:
        pst, pbody, _ = get(a["path"])
        html = pbody.decode("utf-8", "ignore")
        m = re.search(r"الإصدار\s+([0-9][0-9.]*)", html)
        shown = m.group(1) if m else "—"
        print(f"{a['id']}: الإصدار على الصفحة {shown} / في site.json {a['versionName']}")
        if shown != a["versionName"]:
            problems.append(f"صفحة {a['id']} بتعرض إصدار {shown} مش {a['versionName']}")
        if a["apk"] not in html:
            problems.append(f"صفحة {a['id']} مش فيها لينك آخر نسخة: {a['apk']}")
        for path in ("/", "/apps/"):
            kst, kbody, _ = get(path)
            khtml = kbody.decode("utf-8", "ignore")
            if f'الإصدار {a["versionName"]}' not in khtml:
                problems.append(f"كارت {a['id']} في {path} مش عارض آخر إصدار {a['versionName']}")
            if a["apk"] not in khtml:
                problems.append(f"كارت {a['id']} في {path} مش بيشاور على آخر APK")
    return problems


def ver_tuple(text):
    parts = re.findall(r"\d+", text or "")
    return tuple(int(x) for x in parts[:3])


def check_releases():
    """يقارن الإصدار اللي في site.json بأحدث release فعلي على GitHub لكل تطبيق،
    عشان ماننشرش تحديث على GitHub والموقع يفضل على إصدار قديم."""
    problems = []
    st, body, _ = get("/site.json")
    if st != 200:
        return ["site.json مش شغال — مش قادر أتحقق من الـreleases"]
    site = json.loads(body)
    url = "https://api.github.com/repos/mrf-eg/mrf-eg.github.io/releases?per_page=50"
    req = urllib.request.Request(url, headers={
        "User-Agent": "mrf-audit", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            releases = json.loads(r.read())
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            print(f"تنبيه: GitHub API رفض الطلب (HTTP {e.code}) — الفحص ده اتخطى")
            return problems
        return [f"مش قادر أقرا releases من GitHub (HTTP {e.code})"]
    except Exception as exc:  # noqa: BLE001
        return [f"مش قادر أقرا releases من GitHub: {exc}"]

    for a in site["apps"]:
        prefix = a["name"].replace(" ", "-") + "-"
        best = None
        for rel in releases:
            for asset in rel.get("assets") or []:
                name = asset.get("name") or ""
                if name.startswith(prefix) and name.endswith(".apk"):
                    v = name[len(prefix):-4]
                    if best is None or ver_tuple(v) > ver_tuple(best[0]):
                        best = (v, name, rel.get("tag_name"), asset.get("size"))
        if not best:
            print(f"{a['id']}: مفيش release باسم {prefix}*.apk (طبيعي لو الملف على الشجرة)")
            continue
        print(f"{a['id']}: أحدث release {best[1]} (tag {best[2]}) / site.json {a['versionName']}")
        if ver_tuple(best[0]) > ver_tuple(a["versionName"]):
            problems.append(
                f"{a['id']}: فيه release أحدث ({best[0]}) من اللي على الموقع ({a['versionName']})")
        on_release = str(a.get("apkUrl", "")).startswith("https://github.com/")
        if on_release and best[0] != a["versionName"]:
            problems.append(
                f"{a['id']}: الموقع بيشاور على {a['versionName']} بس أحدث release {best[0]}")
        if on_release and best[3] and best[3] != a.get("apkSizeBytes"):
            problems.append(
                f"{a['id']}: حجم الـrelease ({best[3]}) مش مطابق للمانيفست ({a.get('apkSizeBytes')})")
    return problems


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

    print("\n--- لينكات التحميل والإصدارات ---")
    problems.extend(check_downloads())

    print("\n--- أحدث release على GitHub مقابل site.json ---")
    problems.extend(check_releases())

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
