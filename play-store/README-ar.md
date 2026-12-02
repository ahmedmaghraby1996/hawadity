# نشر حواديتي على جوجل بلاي — خطوة بخطوة

## الملفات الجاهزة هنا
| الملف | استخدامه في Play Console |
|---|---|
| `icon-512.png` | App icon |
| `feature-graphic-1024x500.png` | Feature graphic |
| `screenshots/01..06.png` | Phone screenshots (1080×1920) |
| `listing-ar.md` | الاسم والوصف القصير والكامل |
| `console-answers-ar.md` | إجابات فورمات App content |
| `privacy-policy.html` | صفحة سياسة الخصوصية (لازم تترفع على لينك عام) |

## ١) مفتاح التوقيع (مرة واحدة)
1. افتح PowerShell في فولدر `mobile\android` وشغّل:
   `.\make-keystore.ps1`
2. اختار باسورد واكتب اسمك.
3. **اعمل نسخة احتياطية** من `hawadity-upload.jks` و`keystore.properties` في مكانين آمنين. لو ضاعوا مش هتقدر تنزّل تحديثات بسهولة.

## ٢) ملف النشر (AAB)
شغّل في نفس الفولدر:
`.\build-release.ps1`
هيطلع الملف `play-store\hawadity-release.aab`.

## ٣) Play Console
1. play.google.com/console → اعمل حساب مطوّر (٢٥ دولار مرة واحدة) وأكّد هويتك.
2. Create app → الاسم «حواديتي» → App / Free.
3. فعّل **Play App Signing** (الافتراضي) — جوجل بيحتفظ بمفتاح التوزيع، وإنت عندك مفتاح الرفع.
4. App content: اتبع `console-answers-ar.md`.
5. Main store listing: انسخ من `listing-ar.md` وارفع الأيقونة والصور.
6. Testing → Closed testing: ارفع `hawadity-release.aab` وضيف المختبرين (حسب علمي الحسابات الشخصية الجديدة محتاجة حوالي ١٢ مختبِر لمدة ١٤ يوم — اتأكد من الرقم في الكونسول).
7. بعد الاختبار: Production → Create release.

## ٤) التحديثات بعد كده
ممكن تبقى أوتوماتيك: اعمل Service account في Google Cloud، اربطه بالكونسول (Users and permissions)، وادّيني ملف المفتاح بتاعه — وأنا أعمل سكريبت يبني ويرفع النسخة بأمر واحد.
