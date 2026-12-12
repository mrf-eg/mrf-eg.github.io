#!/usr/bin/env python3
"""فحص إلزامي لأي APK قبل رفعه على موقع MRF.

يتأكد من:
  1) وجود classes.dex غير فاضي (من غيرها أندرويد بيرفض الحزمة).
  2) وجود توقيع APK Signature Scheme v2 و v3 (بديل apksigner verify).
  3) إن كل المدخلات غير المضغوطة في الـZIP محاذاة 4 بايت (بديل zipalign -c -v 4).

كل الفحص بـPython القياسي، من غير أي أدوات أندرويد خارجية.

الاستخدام:
    python3 tools/verify-apk.py downloads/MRF-PDF-1.5.apk [ملف تاني ...]

الخروج: 0 لو كله سليم، 1 لو فيه أي فحص فشل (الرفع لازم يتوقف).
"""
import struct
import sys
import zipfile

SIG_BLOCK_MAGIC = b"APK Sig Block 42"
SCHEME_V2_ID = 0x7109871A
SCHEME_V3_ID = 0xF05368C0


def check_dex(zf):
    names = [n for n in zf.namelist() if n == "classes.dex" or
             (n.startswith("classes") and n.endswith(".dex"))]
    if not names:
        return False, "مفيش classes.dex خالص"
    total = sum(zf.getinfo(n).file_size for n in names)
    if total <= 0:
        return False, "classes.dex موجود بس فاضي (0 بايت)"
    return True, f"{len(names)} dex بحجم {total} بايت"


def check_signature_schemes(data):
    """يرجع (v2, v3) من APK Signing Block."""
    eocd_pos = data.rfind(b"PK\x05\x06", max(0, len(data) - 65557))
    if eocd_pos < 0:
        return False, False, "مفيش EOCD (الملف مش ZIP سليم)"
    cd_offset = struct.unpack_from("<I", data, eocd_pos + 16)[0]
    if cd_offset < 24 or cd_offset > len(data):
        return False, False, "central directory offset مش منطقي"
    if data[cd_offset - 16:cd_offset] != SIG_BLOCK_MAGIC:
        return False, False, "مفيش APK Signing Block (يعني مفيش v2/v3)"
    block_size = struct.unpack_from("<Q", data, cd_offset - 24)[0]
    block_start = cd_offset - block_size - 8
    if block_start < 0 or struct.unpack_from("<Q", data, block_start)[0] != block_size:
        return False, False, "APK Signing Block تالف"
    pos = block_start + 8
    end = cd_offset - 24
    found = set()
    while pos + 12 <= end:
        pair_len = struct.unpack_from("<Q", data, pos)[0]
        if pair_len < 4 or pos + 8 + pair_len > end:
            break
        pair_id = struct.unpack_from("<I", data, pos + 8)[0]
        found.add(pair_id)
        pos += 8 + pair_len
    return SCHEME_V2_ID in found, SCHEME_V3_ID in found, ""


def check_zipalign(zf, path):
    bad = []
    stored = 0
    with open(path, "rb") as fh:
        for info in zf.infolist():
            if info.compress_type != zipfile.ZIP_STORED:
                continue
            stored += 1
            fh.seek(info.header_offset)
            header = fh.read(30)
            if len(header) < 30:
                bad.append(info.filename)
                continue
            name_len, extra_len = struct.unpack_from("<HH", header, 26)
            data_offset = info.header_offset + 30 + name_len + extra_len
            if data_offset % 4 != 0:
                bad.append(info.filename)
    return bad, stored


def verify(path):
    print(f"== {path}")
    ok = True
    try:
        zf = zipfile.ZipFile(path)
    except Exception as exc:
        print(f"   FAIL  الملف مش ZIP/APK صالح: {exc}")
        return False

    dex_ok, dex_msg = check_dex(zf)
    print(f"   {'PASS' if dex_ok else 'FAIL'}  classes.dex: {dex_msg}")
    ok = ok and dex_ok

    with open(path, "rb") as fh:
        data = fh.read()
    v2, v3, err = check_signature_schemes(data)
    if err:
        print(f"   FAIL  التوقيع: {err}")
        ok = False
    else:
        print(f"   {'PASS' if v2 else 'FAIL'}  توقيع v2: {v2}")
        print(f"   {'PASS' if v3 else 'FAIL'}  توقيع v3: {v3}")
        ok = ok and v2 and v3

    bad, stored = check_zipalign(zf, path)
    if bad:
        print(f"   FAIL  zipalign 4 بايت: {len(bad)} مدخل غير محاذي، أولهم {bad[:3]}")
        ok = False
    else:
        print(f"   PASS  zipalign 4 بايت: {stored} مدخل غير مضغوط كله محاذي")

    print(f"   ==> {'سليم، ينفع يترفع' if ok else 'مرفوض، متترفعش'}")
    return ok


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    results = [verify(p) for p in argv[1:]]
    if not all(results):
        print("\nفيه ملف واحد على الأقل فشل. الرفع لازم يتوقف.")
        return 1
    print("\nكل الملفات سليمة.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
