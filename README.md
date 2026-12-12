# موقع MRF

موقع التطبيقات بتاع MRF. صفحة رئيسية فيها كارت لكل تطبيق بزر تنزيل مباشر، وصفحة تفاصيل لكل تطبيق، وملف تحديث بيقراه التطبيق نفسه عشان يعرف فيه إصدار أحدث.

## مستضاف فين

- **GitHub Pages** على حساب `nazor-eg` — مجاني، مفيش أي اشتراك أو دومين مدفوع.
- **الرابط:** https://nazor-eg.github.io/mrf/
- **المستودع:** https://github.com/nazor-eg/mrf
- النشر بيحصل أوتوماتيك على فرع `main` (مجلد الجذر). بعد أي `git push` الموقع بيتحدّث خلال دقيقة تقريبًا.

## الملفات

```
index.html              الصفحة الرئيسية (قسم التطبيقات + شرح التحديث)
apps/mrf-pdf.html       صفحة تفاصيل تطبيق MRF PDF وسجل إصداراته
apps/mrf-pdf.json       ملف التحديث اللي التطبيق بيقراه
apps/index.json         قايمة كل التطبيقات ومسارات ملفات التحديث
downloads/              ملفات الـAPK المنشورة
assets/style.css        التنسيقات (أسود فحمي + ذهبي، خط Cairo)
assets/main.js          الوضع الليلي وحركة الظهور
assets/fonts/           خط Cairo مدمج (بدون طلب من جوجل)
assets/icons/           أيقونات التطبيقات
404.html                صفحة الخطأ
deploy.sh               سكريبت النشر (commit + push)
```

## إزاي تضيف إصدار جديد

1. حط ملف الـAPK الجديد في `downloads/`.
2. عدّل `apps/mrf-pdf.json`:
   - `versionCode` — لازم يكون أكبر من اللي قبله.
   - `versionName` — اسم الإصدار اللي بيتعرض.
   - `apkUrl` — مسار الملف الجديد على الموقع.
   - `apkSizeBytes` و `sha256` — من الملف الجديد (`sha256sum`).
   - `changelog` — آخر التغييرات.
3. عدّل رقم الإصدار اللي في الكارت في `index.html` والرابط، وزوّد سجل الإصدارات في `apps/mrf-pdf.html`.
4. انشر: `./deploy.sh` (أو `git add -A && git commit -m "..." && git push`).

## التطبيق بيقرا التحديث إزاي

التطبيق بيعمل طلب `GET` على:

```
https://nazor-eg.github.io/mrf/apps/mrf-pdf.json
```

ويقارن `versionCode` اللي في الملف بالـ`versionCode` بتاع نسخته:

- لو بتاع الموقع أكبر → فيه تحديث: يعرض للمستخدم، وينزّل الـAPK من `apkUrl`، ويبدأ التثبيت.
- لو نفسه أو أصغر → مفيش تحديث.

مثال الرد:

```json
{
  "id": "mrf-pdf",
  "versionCode": 2,
  "versionName": "1.1",
  "apkUrl": "https://nazor-eg.github.io/mrf/downloads/MRF-PDF-1.1.apk",
  "changelog": ["..."]
}
```

## النشر من جهاز تاني

`deploy.sh` بيستخدم توكن GitHub في ملف برّه المستودع (مش محفوظ في الكود):

```bash
echo "<github-token>" > ~/.mrf-gh-token
chmod 600 ~/.mrf-gh-token
./deploy.sh
```

التوكن المستخدم دلوقتي صلاحيته 30 يوم، فلو النشر رفض بعد كده: اعمل توكن جديد من GitHub → Settings → Developer settings → Personal access tokens (classic) بصلاحية `repo`، وحطه في نفس الملف.
