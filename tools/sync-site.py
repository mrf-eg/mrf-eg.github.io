#!/usr/bin/env python3
"""يولّد أجزاء الموقع الميكانيكية من ملفات المانيفست (apps/*.json).

المصدر الوحيد للحقيقة هو مانيفست كل تطبيق: الإصدار، versionCode، لينك الملف،
الحجم، البصمة، وتاريخ النشر. السكربت بيحدّث منها:

  - site.json (بيانات التطبيقات)
  - كروت التطبيقات في index.html و apps/index.html
  - صفحة التفاصيل: العنوان، شريط الإصدار/التاريخ/الحجم، زرار التنزيل،
    «معلومات الملف»، وإدخال الإصدار الجديد في سجل الإصدارات لو مش موجود

لو الملف موجود في downloads/ بيتحسب الحجم والبصمة منه هو (مش من المانيفست)،
ولو اختلف عن المانيفست السكربت بيقف ويقول.

الاستخدام:
    python3 tools/sync-site.py            # يكتب التعديلات
    python3 tools/sync-site.py --check    # يعرض الانحرافات بس، من غير كتابة
    python3 tools/sync-site.py --quiet    # يكتب، ويطبع سطور التغييرات بس

الخروج: 0 لو كل حاجة متزامنة (أو اتزامنت)، 1 لو فيه مشكلة محتاجة تدخل.
"""
import argparse
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
             "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


class SyncError(Exception):
    pass


def ar_date(iso):
    try:
        y, m, d = (int(x) for x in iso.split("-"))
        return f"{d} {MONTHS_AR[m - 1]} {y}"
    except Exception:  # noqa: BLE001
        raise SyncError(f"تاريخ مش مفهوم في المانيفست: {iso!r}")


def fmt_size(nbytes):
    """نفس اصطلاح الموقع: 1024-based، منزلة عشرية واحدة للميجا، صحيح للكيلو."""
    if nbytes is None:
        raise SyncError("حجم الملف مش معروف")
    mib = nbytes / 1048576
    if mib >= 1:
        text = f"{mib:.1f}".rstrip("0").rstrip(".")
        return f"{text} م.ب"
    kib = nbytes / 1024
    return f"{kib:.0f} ك.ب"


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


DRY = False  # في وضع الفحص مبنكتبش حاجة على الديسك


def write(path, text):
    if DRY:
        return
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def sub1(pattern, repl, text, where):
    """استبدال لازم يطابق مرة واحدة بالظبط، وإلا بنوقف بدل ما نكتب فوق حاجة غلط."""
    new, n = re.subn(pattern, repl, text, count=1)
    if n != 1:
        raise SyncError(f"مش لاقي مكان التعديل في {where} (المطابقات: {n})")
    return new


def local_path(url):
    """مسار الملف المحلي لو اللينك على الموقع نفسه (/downloads/...)."""
    if not url:
        return None
    path = url
    if path.startswith("https://mrf-eg.github.io"):
        path = path[len("https://mrf-eg.github.io"):]
    if path.startswith("/"):
        full = os.path.join(ROOT, path.lstrip("/"))
        return full if os.path.isfile(full) else None
    return None


def site_url(url):
    """لينك الملف على الموقع نفسه يتكتب نسبي زي باقي اللينكات."""
    prefix = "https://mrf-eg.github.io"
    return url[len(prefix):] if url.startswith(prefix) else url


def file_facts(url, manifest_size, manifest_sha):
    """الحجم والبصمة: من الملف المحلي لو موجود، وإلا من المانيفست."""
    full = local_path(url)
    if full:
        data = open(full, "rb").read()
        size, sha = len(data), hashlib.sha256(data).hexdigest()
        if manifest_size is not None and manifest_size != size:
            raise SyncError(
                f"{os.path.basename(full)}: الحجم في الملف {size} مش زي المانيفست {manifest_size}")
        if manifest_sha and manifest_sha.lower() != sha:
            raise SyncError(
                f"{os.path.basename(full)}: البصمة في الملف {sha} مش زي المانيفست {manifest_sha}")
        return size, sha
    if manifest_size is None or not manifest_sha:
        raise SyncError(f"مفيش ملف محلي ولا حجم/بصمة في المانيفست للينك {url}")
    return manifest_size, manifest_sha


def app_facts(app):
    """كل اللي الصفحات والكروت محتاجاه لتطبيق واحد، من مانيفسته."""
    mpath = os.path.join(ROOT, app["manifest"].lstrip("/"))
    if not os.path.isfile(mpath):
        raise SyncError(f"مانيفست مش موجود: {app['manifest']}")
    man = json.loads(read(mpath))
    url = man.get("apkUrl") or man.get("downloadUrl") or app.get("apk")
    if not url:
        raise SyncError(f"{app['id']}: مفيش لينك ملف في المانيفست")
    size, sha = file_facts(url, man.get("apkSizeBytes") or man.get("downloadSizeBytes"),
                           man.get("sha256"))
    return {
        "id": app["id"],
        "versionName": str(man["versionName"]),
        "versionCode": man.get("versionCode"),
        "url": site_url(url),
        "fileName": os.path.basename(url.split("?")[0]),
        "size": fmt_size(size),
        "sizeBytes": size,
        "sha256": sha,
        "publishedAt": man["publishedAt"],
        "date": ar_date(man["publishedAt"]),
        "changelog": [c for c in (man.get("changelog") or []) if c.strip()],
    }


def set_chips(block, f, where):
    """شريط الميتا: الإصدار، التاريخ، الحجم. باقي الشرائح (المنصة/المميزات) بتفضل زي ما هي."""
    block = sub1(r'(<span class="chip chip-gold">)الإصدار [^<]*(</span>)',
                 lambda m: m.group(1) + f"الإصدار {f['versionName']}" + m.group(2), block, where)
    block = sub1(r'(<span class="chip">)آخر تحديث [^<]*(</span>)',
                 lambda m: m.group(1) + f"آخر تحديث {f['date']}" + m.group(2), block, where)
    block = sub1(r'(<span class="chip">)[0-9.]+ (?:م\.ب|ك\.ب)(</span>)',
                 lambda m: m.group(1) + f["size"] + m.group(2), block, where)
    return block


def set_download(block, f, where):
    """زرار التنزيل: اللينك واسم الملف بس، والأيقونة والنص بيفضلوا زي ما هم."""
    return sub1(r'(<a class="btn btn-gold" href=")[^"]*(" download=")[^"]*(")',
                lambda m: m.group(1) + f["url"] + m.group(2) + f["fileName"] + m.group(3),
                block, where)


def card_slice(html, icon):
    i = html.find(f'<img class="app-icon" src="{icon}"')
    if i < 0:
        raise SyncError(f"مش لاقي كارت الأيقونة {icon}")
    start = html.rfind("<article", 0, i)
    end = html.find("</article>", i)
    if start < 0 or end < 0:
        raise SyncError(f"حدود الكارت مش واضحة للأيقونة {icon}")
    return start, end + len("</article>")


def update_cards(facts):
    changed = []
    for page in ("index.html", "apps/index.html"):
        path = os.path.join(ROOT, page)
        html = read(path)
        original = html
        for f in facts:
            icon = f"/assets/icons/{f['id']}.png"
            start, end = card_slice(html, icon)
            card = html[start:end]
            new = set_download(set_chips(card, f, f"{page} كارت {f['id']}"), f,
                               f"{page} كارت {f['id']}")
            if new != card:
                changed.append(f"{page}: كارت {f['id']} → {f['versionName']} / {f['date']} / {f['size']}")
            html = html[:start] + new + html[end:]
        if html != original:
            write(path, html)
    return changed


def release_block(f):
    lines = "\n".join(f"            <li>{c}</li>" for c in f["changelog"])
    if not lines:
        lines = "            <li>تحديث جديد.</li>"
    return f"""        <div class="release">
          <div class="release-head">
            <strong>{f['versionName']}</strong>
            <span class="chip chip-gold">versionCode {f['versionCode']}</span>
            <time datetime="{f['publishedAt']}">{f['date']}</time>
          </div>
          <ul>
{lines}
          </ul>
        </div>
"""


def update_page(app, f):
    path = os.path.join(ROOT, app["path"].lstrip("/"))
    if not os.path.isfile(path):
        raise SyncError(f"صفحة التطبيق مش موجودة: {app['path']}")
    html = read(path)
    original = html
    name = app["name"]

    # العنوان (لو الصفحة بتكتب الإصدار في العنوان)
    html = re.sub(rf'(<title>){re.escape(name)} — الإصدار [^<|]*?(\s*\| MRF</title>)',
                  lambda m: m.group(1) + f"{name} — الإصدار {f['versionName']}" + m.group(2),
                  html, count=1)

    # شريط الميتا في الهيرو + زرار التنزيل
    i = html.find('<div class="app-meta">')
    if i < 0:
        raise SyncError(f"مش لاقي شريط الميتا في {app['path']}")
    end = html.find("</div>", i) + len("</div>")
    hero = html[i:end]
    new_hero = set_chips(hero, f, f"{app['path']} الهيرو")
    html = html[:i] + new_hero + html[end:]
    # أول زرار دهبي في الصفحة هو زرار التنزيل في الهيرو
    html = set_download(html, f, f"{app['path']} زرار التنزيل")

    # «معلومات الملف» لو الصفحة فيها البانل ده
    if "معلومات الملف" in html:
        i = html.find("معلومات الملف")
        j = html.find('<ul class="clean">', i)
        if j < 0:
            raise SyncError(f"{app['path']}: بانل معلومات الملف بدون قائمة")
        end = html.find("</ul>", j) + len("</ul>")
        info = html[j:end]
        if re.search(r"versionCode", info):
            new_info = sub1(r"(<li>الإصدار: )[^<(]*( \((?:<span dir=\"ltr\">)?versionCode )\d+",
                            lambda m: m.group(1) + f["versionName"] + m.group(2) + str(f["versionCode"]),
                            info, f"{app['path']} معلومات الملف (الإصدار)")
        else:
            new_info = sub1(r"(<li>الإصدار: )[^<]*(</li>)",
                            lambda m: m.group(1) + f["versionName"] + m.group(2),
                            info, f"{app['path']} معلومات الملف (الإصدار)")
        new_info = sub1(r"(<li>آخر تحديث: )[^<]*(</li>)",
                        lambda m: m.group(1) + f["date"] + m.group(2),
                        new_info, f"{app['path']} معلومات الملف (التاريخ)")
        new_info = sub1(r"(<li>الحجم: )[^—]*( — بصمة SHA-256: <span dir=\"ltr\"[^>]*>)[a-f0-9]+(</span></li>)",
                        lambda m: m.group(1) + f["size"] + m.group(2) + f["sha256"] + m.group(3),
                        new_info, f"{app['path']} معلومات الملف (الحجم/البصمة)")
        html = html[:j] + new_info + html[end:]

    # سجل الإصدارات: نضيف الإصدار الحالي لو مش موجود
    if '<div class="timeline">' in html and f"<strong>{f['versionName']}</strong>" not in html:
        anchor = '<div class="timeline">\n'
        if anchor not in html:
            raise SyncError(f"{app['path']}: سجل الإصدارات بشكل غير متوقع")
        html = html.replace(anchor, anchor + release_block(f), 1)

    if html != original:
        write(path, html)
        return [f"{app['path']} → {f['versionName']} / {f['date']} / {f['size']}"]
    return []


def detect_indent(raw):
    """نفس تنسيق الملف الحالي (مسافتين أو مسافة) عشان الفرق يبان في السطور اللي اتغيرت بس."""
    for line in raw.splitlines()[1:]:
        stripped = line.lstrip(" ")
        if stripped and stripped != line:
            return len(line) - len(stripped)
    return 1


def update_site_json(facts):
    path = os.path.join(ROOT, "site.json")
    raw = read(path)
    site = json.loads(raw)
    by_id = {f["id"]: f for f in facts}
    changed = []
    for app in site["apps"]:
        f = by_id.get(app["id"])
        if not f:
            continue
        updates = {
            "versionName": f["versionName"],
            "versionCode": f["versionCode"],
            "apk": f["url"],
            "apkFileName": f["fileName"],
            "size": f["size"],
            "publishedAt": f["publishedAt"],
        }
        for key, value in updates.items():
            if app.get(key) != value:
                changed.append(f"site.json: {app['id']}.{key}: {app.get(key)!r} → {value!r}")
                app[key] = value
    if changed:
        write(path, json.dumps(site, ensure_ascii=False, indent=detect_indent(raw)) + "\n")
    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="اعرض الانحرافات من غير كتابة")
    ap.add_argument("--quiet", action="store_true", help="اطبع التغييرات بس")
    args = ap.parse_args()

    site = json.loads(read(os.path.join(ROOT, "site.json")))
    facts = []
    problems = []
    for app in site["apps"]:
        try:
            facts.append(app_facts(app))
        except SyncError as exc:
            problems.append(f"{app['id']}: {exc}")

    if problems:
        for p in problems:
            print(f"مشكلة: {p}", file=sys.stderr)
        return 1

    if args.check:
        global DRY
        DRY = True
        drift = []
        drift += update_site_json(facts)
        drift += update_cards(facts)
        for app in site["apps"]:
            try:
                drift += update_page(app, next(f for f in facts if f["id"] == app["id"]))
            except SyncError as exc:
                problems.append(str(exc))
        for d in drift:
            print(d)
        for p in problems:
            print(f"مشكلة: {p}", file=sys.stderr)
        if not drift and not problems:
            print("كل حاجة متزامنة مع المانيفستات.")
        return 1 if (drift or problems) else 0

    changed = []
    changed += update_site_json(facts)
    changed += update_cards(facts)
    for app in site["apps"]:
        try:
            changed += update_page(app, next(f for f in facts if f["id"] == app["id"]))
        except SyncError as exc:
            problems.append(str(exc))

    for p in problems:
        print(f"مشكلة: {p}", file=sys.stderr)
    if problems:
        return 1
    if changed:
        for c in changed:
            print(c)
    elif not args.quiet:
        print("كل حاجة متزامنة مع المانيفستات.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
