# موقع MRF

موقع MRF مش صفحة واحدة: كل قسم صفحة مستقلة، والناڤيجيشن والفوتر بيتولّدوا من ملف واحد (`site.json`). دلوقتي فيه قسمين — التطبيقات، وعن MRF — وأي قسم جديد بيتضاف من غير ما تلمس كود.

## مستضاف فين

- **GitHub Pages** على حساب GitHub باسم `mrf-eg` — مجاني، مفيش أي اشتراك ولا دومين مدفوع.
- **الرابط:** https://mrf-eg.github.io/
- **المستودع:** https://github.com/mrf-eg/mrf-eg.github.io
- النشر أوتوماتيك على فرع `main` (مجلد الجذر). بعد أي `git push` الموقع بيتحدّث خلال دقيقة تقريبًا.

## شكل الملفات

```
index.html                 الرئيسية: هيرو + كروت الأقسام
apps/index.html            قسم التطبيقات (كروت كل التطبيقات)
apps/mrf-pdf.html          صفحة تطبيق MRF PDF (تفاصيل + سجل إصدارات)
apps/mrf-pdf.json          ملف تحديث التطبيق اللي التطبيق بيقراه
about.html                 قسم "عن MRF" (نموذج لقسم مش تطبيق)
site.json                  ★ ملف القايمة: الأقسام + التطبيقات + الناڤ
downloads/                 ملفات الـAPK المنشورة
assets/style.css           التنسيقات (فحمي + ذهبي، خط Cairo)
assets/main.js             الناڤ والفوتر وكروت الأقسام والتطبيقات + الوضع الليلي
assets/fonts/              خط Cairo مدمج (بدون طلب من جوجل)
assets/icons/              أيقونات التطبيقات
404.html                   صفحة الخطأ
deploy.sh                  سكريبت النشر (commit + push)
```

## إزاي تضيف قسم جديد (٣ خطوات)

1. **اعمل الصفحة**: انسخ `about.html` باسم جديد، مثلًا `contact.html`، وغيّر المحتوى. سيب الهيدر والفوتر زي ما هما (`id="siteNav"` و`id="siteFooterLinks"` بيتعبّوا أوتوماتيك).
2. **ضيف سطر واحد في `site.json`**، جوّه `sections`:
   ```json
   { "title": "تواصل", "path": "/contact.html", "icon": "info", "description": "وصف قصير يظهر في الكارت." }
   ```
   وكمان سطر في `nav` عشان يظهر في القايمة:
   ```json
   { "title": "تواصل", "path": "/contact.html" }
   ```
3. **انشر**: `./deploy.sh`

خلاص — الكارت في الرئيسية واللينك في الناڤ والفوتر بيظهروا لوحدهم.

## إزاي تضيف تطبيق جديد

1. حط الـAPK في `downloads/`.
2. اعمل `apps/<اسم-التطبيق>.json` (ملف التحديث) و`apps/<اسم-التطبيق>.html` (صفحة التفاصيل) على نمط MRF PDF.
3. ضيف التطبيق في `site.json` جوّه `apps`:
   ```json
   {
     "id": "mrf-x", "name": "MRF X", "path": "/apps/mrf-x.html",
     "manifest": "/apps/mrf-x.json", "icon": "/assets/icons/mrf-x.png",
     "subtitle": "سطر تعريفي", "description": "وصف الكارت.",
     "versionName": "1.0", "versionCode": 1,
     "apk": "/downloads/MRF-X-1.0.apk", "apkFileName": "MRF-X-1.0.apk",
     "size": "2.1 م.ب", "minAndroid": "Android 7+", "tags": ["بدون إعلانات"]
   }
   ```
4. انشر. الكارت بيظهر في `/apps/` أوتوماتيك.

## إزاي تنزل إصدار جديد لتطبيق موجود

1. حط الـAPK الجديد في `downloads/`.
2. عدّل `apps/<app>.json`: `versionCode` (لازم يزيد)، `versionName`، `apkUrl`، `apkSizeBytes`، `sha256`، `changelog`.
3. عدّل `site.json` (نفس رقم الإصدار في الكارت) وصفحة التطبيق (سجل الإصدارات + الرابط).
4. `./deploy.sh`

## بوابة الفحص قبل النشر (إلزامية)

مفيش ملف بيتنشر من غير ما يعدّي الفحصين دول:

```bash
python3 tools/verify-apk.py downloads/*.apk   # قبل الرفع
python3 tools/audit-site.py                   # بعد النشر
```

**`tools/verify-apk.py`** بيرفض أي APK فيه:
- مفيش `classes.dex` أو فاضي (أندرويد بيرفض الحزمة برسالة "حزمة غير صالحة").
- توقيع APK Signature Scheme **v2** أو **v3** ناقص.
- مدخلات ZIP غير المضغوطة مش محاذاة 4 بايت (بديل `zipalign -c -v 4`).

**`tools/audit-site.py`** بيفحص الموقع المنشور: كل صفحة ولينك وأصل بيرجع 200، كل APK موجود وفيه dex،
وكل ملف تحديث JSON بيتفسّر وبيشاور على APK موجود بحجم وبصمة مطابقين، وكل تطبيق في `site.json` كامل.

`deploy.sh` بيشغّل الاتنين أوتوماتيك: الفحص الأول قبل الـcommit (وبيرفض النشر لو فشل)،
والثاني بعد الـpush (بيرجع بكود خطأ لو فيه أي مشكلة).

## ليه الحاجات دي مهمة

مرة اترفعت نسخة APK من غير `classes.dex` وأندرويد رفضها على الأجهزة. من ساعتها الفحص بقى إلزامي،
وبيتشغّل على كل الملفات اللي في `downloads/` مش الملف الجديد بس.

## التطبيق بيقرا التحديث إزاي

```
GET https://mrf-eg.github.io/apps/mrf-pdf.json
```

التطبيق يقارن `versionCode` اللي في الملف بالـ`versionCode` بتاع نسخته: لو بتاع الموقع أكبر → فيه تحديث، يعرضه وينزّل `apkUrl` ويبدأ التثبيت. لو نفسه أو أصغر → مفيش تحديث. لو الطلب فشل (مفيش نت) يكمل عادي.

```json
{
  "id": "mrf-pdf",
  "versionCode": 3,
  "versionName": "1.2",
  "apkUrl": "https://mrf-eg.github.io/downloads/MRF-PDF-1.2.apk",
  "changelog": ["..."]
}
```

## النشر من جهاز تاني

`deploy.sh` بيقرا التوكن من ملف برّه المستودع (مش محفوظ في الكود):

```bash
echo "<github-token>" > ~/.mrf-gh-token
chmod 600 ~/.mrf-gh-token
./deploy.sh
```

### توليد توكن نشر جديد (حساب mrf-eg)

1. سجّل دخول على https://github.com بحساب `mrf-eg`.
2. من الصورة الشخصية: **Settings** → **Developer settings** → **Personal access tokens** → **Tokens (classic)**.
3. **Generate new token (classic)** → اسم زي `mrf-site-deploy` → اختار مدة الصلاحية.
4. علّم على صلاحية **`repo`** بس.
5. **Generate token** وانسخ التوكن (`ghp_...`) فورًا — مش هيتعرض تاني.
6. حطه في `~/.mrf-gh-token`، أو استخدمه كـ`GH_TOKEN`.

لو التوكن ضاع أو انتهت صلاحيته: امسحه من نفس الصفحة واعمل واحد جديد بنفس الخطوات.

كلمة سر حساب `mrf-eg` محفوظة في الـvault باسم `GitHub MRF`.
