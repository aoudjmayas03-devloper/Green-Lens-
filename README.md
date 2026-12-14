# GreenLens DZ — دليل التشغيل

مشروع من ثلاثة أجزاء: **backend/** (واجهة API بـ Python وFastAPI)، **app/** (تطبيق المستخدم PWA)، **admin/** (لوحة الإدارة).
القرارات المعتمدة والمؤجلة مسجلة في `docs/DECISIONS.md`.

## 1) المتطلبات
Docker Desktop، وNode.js 20، وحساب GitHub. (Python 3.12 فقط إن أردت تشغيل الاختبارات محليًا.)

## 2) الإعداد (مرة واحدة)
```bash
cp .env.example .env
```
افتح `.env` وغيّر:
- `POSTGRES_PASSWORD` وكلمة المرور داخل `DATABASE_URL` (نفس القيمة).
- `SECRET_KEY`: ولّدها بـ `python -c "import secrets;print(secrets.token_urlsafe(48))"`.
- **البريد (Brevo):** أنشئ حسابًا مجانيًا، وثّق بريد المرسِل، ثم من صفحة SMTP & API خذ بيانات SMTP وضعها في `SMTP_USER` و`SMTP_PASSWORD` و`SMTP_FROM`. (تأكد من `SMTP_HOST` و`SMTP_PORT` من لوحة Brevo.)
- **التعرف الأساسي:** أنشئ مفتاحًا من Pl@ntNet وضعه في `PLANTNET_API_KEY`.

### إضافة Llama 3.2 Vision (اختيارية إلى حين إعداد Cloudflare)
يستخدم GreenLens DZ نموذج `@cf/meta/llama-3.2-11b-vision-instruct` عبر Cloudflare Workers AI كمراجع بصري ثانٍ بجانب Pl@ntNet. لا يُعرض التعرف إلا إذا اتفق الاسمان العلميان على مستوى الجنس والنوع.

1. أنشئ/استخدم حساب Cloudflare وافتح Workers AI.
2. وافق بنفسك على Meta License وAcceptable Use Policy الخاصة بالنموذج قبل تفعيله.
3. أنشئ API Token بصلاحية تشغيل Workers AI، وانسخ Account ID من لوحة Cloudflare.
4. أضف في متغيرات بيئة خدمة **GreenLens backend نفسها** على Render:
   - `CLOUDFLARE_ACCOUNT_ID`
   - `CLOUDFLARE_API_TOKEN` (سرّي، لا تضعه في الواجهة أو GitHub)
   - `LLAMA_LICENSE_ACCEPTED=true` بعد الموافقة الفعلية على الترخيص
   - `LLAMA_VISION_ENABLED=true`
5. اترك `LLAMA_VISION_MODEL` على القيمة الافتراضية ما لم تتغير وثائق Cloudflare.

يظل التطبيق قادراً على العمل بـ Pl@ntNet فقط ما دام Llama غير مفعّل. عند تفعيله، يؤدي اختلاف النتيجتين أو غياب تأكيد واضح من Llama إلى إرجاع «لم يتم التعرف» بدلاً من تخمين نوع النبات. لا يضمن أي نموذج تعرفاً علمياً صحيحاً دائماً. قد تُفرض رسوم استخدام بحسب خطة Cloudflare والاستهلاك؛ راجع الأسعار قبل تفعيل الخدمة.

### الدخول عبر Google (اختياري)
1. في console.cloud.google.com أنشئ مشروعًا مجانيًا ← APIs & Services ← OAuth consent screen (External) ← Credentials ← Create credentials ← **OAuth client ID** من نوع Web application.
2. في **Authorized JavaScript origins** أضف `http://localhost:5173` وعنوان GitHub Pages لاحقًا.
3. ضع المعرّف في `GOOGLE_CLIENT_ID` (ملف `.env` الرئيسي) وفي `VITE_GOOGLE_CLIENT_ID` (ملف `app/.env`). بدونه يختفي زر Google.
4. إن كانت قاعدة البيانات منشأة مسبقًا نفّذ مرة واحدة:
   `docker compose exec db psql -U greenlens -d greenlens -c "ALTER TABLE users ADD COLUMN google_sub VARCHAR(64); CREATE UNIQUE INDEX ix_users_google_sub ON users (google_sub);"`

## 3) تشغيل الخادم
```bash
docker compose up -d --build
docker compose exec api python -m app.cli create-admin --email بريدك@example.com
docker compose exec api python -m app.cli seed-demo      # 5 نباتات تجريبية (مسودات)
```
اختبار سريع: افتح http://localhost:8000/docs (يظهر فقط خارج وضع الإنتاج).

## 4) تشغيل الواجهتين
```bash
cd app   && cp .env.example .env && npm install && npm run dev     # http://localhost:5173
cd admin && cp .env.example .env && npm install && npm run dev     # http://localhost:5174
```
في Chrome على الهاتف: افتح عنوان التطبيق ثم قائمة ⋮ ← «تثبيت التطبيق» (PWA).

## 5) تجهيز البيانات قبل المعرض (مهم)
لا يظهر أي نبات للجمهور قبل المراجعة. من لوحة الإدارة (سجّل الدخول وفعّل 2FA عند أول دخول):
1. **المصادر:** أنشئ مصدرًا بعنوان وترخيص (إلزامي)، ثم اضغط «توثيق».
2. **النباتات:** افتح النبات، حدّد حالة الأصل والفصيلة، اربط المصدر، وأضف نقاط التوزيع (للخريطة) وصورًا مرخّصة إن وُجدت.
3. اضغط «إرسال للمراجعة» ثم «نشر». سيعرض لك النظام ما يمنع النشر إن بقي شيء ناقص.
4. لإنشاء حسابات محرر/مراجع: سجّل المستخدم من التطبيق، ثم غيّر دوره من «الحسابات» (يلزم حساب superadmin).

## 6) النشر على GitHub
```bash
git init && git add . && git commit -m "GreenLens DZ"
git branch -M main && git remote add origin https://github.com/اسمك/اسم-المستودع.git && git push -u origin main
```
- لا ترفع ملف `.env` أبدًا (محمي بـ `.gitignore`).
- اختبارات الخادم وبناء الواجهتين تعمل تلقائيًا في تبويب **Actions** عند كل push: هذه أسهل طريقة لرؤية نتيجة `pytest`.
- لنشر **تطبيق المستخدم** على GitHub Pages: Settings ← Pages ← Source: **GitHub Actions**، ثم Settings ← Secrets and variables ← Actions ← Variables وأضف `VITE_API_URL` = عنوان الخادم. وأضف عنوان Pages إلى `CORS_ORIGINS` في `.env`.
- ملاحظة: GitHub Pages يستضيف الواجهة فقط. لكي يستعمل الزوار هواتفهم يجب أن يكون الخادم متاحًا لهم عبر HTTPS (مثلًا من حاسوبك عبر نفق مؤقت، أو منصة استضافة). لم أحسم هذا القرار بعد.

## 7) النسخ الاحتياطي والصيانة
```bash
./scripts/backup.sh          # نسخة PostgreSQL (تشفير اختياري: export BACKUP_PASSPHRASE='...')
./scripts/restore-test.sh    # يختبر أن آخر نسخة قابلة للاستعادة
docker compose exec api python -m app.cli purge   # حذف البيانات التقنية المنتهية
```
النسخ تحتوي بيانات شخصية: احتفظ بها بعيدًا عن المستودع.

## 8) قائمة فحص قبل المعرض
- [ ] وصل رمز OTP فعلًا إلى بريد حقيقي (تسجيل جديد).
- [ ] جرّب التعرف بصور نباتات جزائرية حقيقية وتحقق من التغطية.
- [ ] 10 نباتات على الأقل منشورة بمصادر وتراخيص، مع نقاط توزيع للخريطة.
- [ ] جرّب التثبيت على هاتف حقيقي، وكل اللغات الثلاث.
- [ ] أضف صفحة الاعتمادات (موجودة) وتأكد من عبارة الشكر المطلوبة في شروط Pl@ntNet.
- [ ] خذ نسخة احتياطية واختبر استعادتها.
