# دليل حزمة مراجعة الكود والأداء ومتابعة المشاكل (`v2.0.0`)

حزمة مهارات [CodebaseCleanup](https://github.com/hzmsalah/CodebaseCleanup) (الإصدار **2.0.0** بترخيص MIT، بتطوير مشترك بين **[Hazem Salah](https://github.com/hzmsalah)** و**[Ammar Shihattah](https://github.com/ammar-shihatah)**). الحزمة مقسّمة إلى **٥ مهارات متكاملة**: تقدر تستخدم كل مهارة لوحدها بخفة، أو تشغّل **`/project-audit`** كمسار واحد شامل بيجمع الكود والأداء والتوثيق والويب وAndroid ومتابعة المشاكل بين الإصدارات. مفيش أي اتصال تلقائي بالسيرفر أو بقاعدة البيانات.

## المهارات الموجودة في الحزمة

| المهارة | إمتى تستخدمها؟ | بتعمل إيه؟ |
| :--- | :--- | :--- |
| **`project-audit`** *(المسار الشامل)* | مراجعة شاملة لمنتج كامل ومقارنة بآخر تقرير | بتشغّل كل المهارات المتاحة في خطوة واحدة: بتقرأ آخر سجل، وتراجع الكود والويب والتوثيق والأداء وAndroid، وتطلع التقرير التفصيلي وملخص الحلول HTML/Markdown/Excel. |
| **`codebase-cleanup-audit`** | فحص سريع أو شامل للكود والويب بس | مراجعة كود خفيفة ومباشرة (بدون Python أو سجل خارجي إجباري) مع بوابة تحقق صارمة وتقسيم الدفعات A/B/C وإصلاح متدرج آمن. |
| **`api-server-performance`** | بطء API، زيادة 5xx، ضغط سيرفر أو SQL | مقارنة أوفلاين لسجلات Nginx (`api_window.py`) وموارد لينكس (`host_sample.py`) وSQL (`sql-server.md`) مع دعم `--lang ar` و`--lang en`. |
| **`android-vitals`** | فحص تحسين DEX وR8 وملفات ProGuard | قراءة تحليل `android analyze` أوفلاين (`android_vitals.py --lang ar\|en`) وفحص حد ٢٥٪ ونسخ R8 المصابة والهدف الاختياري `--target`. |
| **`audit-history`** | متابعة سجل المشاكل وتوثيق ProjectDocs | حفظ السجل التراكمي خارج Git (`~/.local/state/codebase-audit`) بالـ٥ حالات، وتوليد ملخص A4 HTML وMarkdown وExcel بالعربي (`--lang ar`) أو الإنجليزي (`--lang en`)، وفحص/تنظيم التوثيق بـProjectDocs. |

**طلب جاهز للمسار الشامل**

> `/project-audit` راجع المشروع المفتوح بأجزائه المتاحة. قارن بآخر تقرير، وطابق دليل المشروع مع الكود، وراجع الموبايل والاتجاه العربي وإتاحة الاستخدام وJavaScript وSQL. قارن تحليلات DEX المتاحة. اختم بالحلول والتغييرات المتوقعة ومخاطر التنفيذ. مراجعة بس من غير بناء أو نشر أو تعديل.

---

## التثبيت (مرة واحدة لكل مشاريعك)

### الطريقة ١: مباشرة من GitHub لكل أدوات الـAI (Antigravity، Claude Code، Codex، Cursor)
```sh
# تثبيت الحزمة كاملة (الـ٥ مهارات)
npx skills add hzmsalah/CodebaseCleanup

# أو تثبيت مهارة واحدة بس (مثلاً مراجعة الكود الخفيفة)
npx skills add hzmsalah/CodebaseCleanup --skill codebase-cleanup-audit
```

### الطريقة ٢: من نسخة محلية باستخدام `install.py`
افتح Terminal جوه مجلد الريبو (تحتاج Python 3.10+ وNode.js 20+ وGit):
```sh
# تثبيت الـ٥ مهارات في ~/.agents/skills/
python3 install.py

# أو تثبيت مهارة محددة بس، أو لمشروع واحد
python3 install.py --skill codebase-cleanup-audit
python3 install.py --project "/path/to/project"
```
للمعاينة زوّد `--dry-run`. المثبّت بيحافظ على أي تعديلات موجودة وما بيكتبش أي ملفات جزئية لو فيه تعارض. افتح جلسة جديدة بعد التثبيت.

---

## متابعة المشاكل تلقائيًا (`audit-history` و`project-audit`)

لما تشغّل **`/project-audit`** (أو **`/audit-history`**)، المراجع بيقرأ آخر سجل للمشروع قبل الفحص، ويحدد الحالة من الأدلة فقط، ويحفظ نسخة جديدة خارج Git. كل مشكلة بتحتفظ برقمها بين الإصدارات.

| الحالة (عربي `--lang ar`) | الحالة (إنجليزي `--lang en`) | إمتى تظهر؟ |
| :--- | :--- | :--- |
| 🔴 لسه موجودة | Still Open | الكود الحالي أو التجربة أكّدوا استمرار المشكلة أو رجوعها. |
| 🟠 اتصلحت جزئيًا | Partially Fixed | اتأكدنا من إصلاح جزء وحددنا إيه اللي لسه فيه مشكلة. |
| 🟢 اتصلحت واتختبرت | Fixed & Verified | اتراجع التغيير ونجح اختبار محدد لكل الحالات المرتبطة بالبند على نفس النسخة. |
| 🟣 مشكلة جديدة | New Issue | أول مرة نلاقي السبب ده ونوثّقه بدليل. |
| ⚪ محتاجة تحقق | Needs Verification | البند خارج نطاق المراجعة الحالية، أو الدليل أو الاختبار مش كافي. |

**كل مشروع له سجل منفصل** تحت `~/.local/state/codebase-audit` (أو المسار المحدد في `CODEBASE_AUDIT_REPORTS`). بعد كل مراجعة بتلاقي:
- السجل الكامل (JSON + Markdown)
- ملخص الحلول والتغييرات (`Audit-Summary` بصيغة Markdown ونسخة HTML بتفتح على الموبايل وتتطبع PDF على A4)
- ملف Excel اختياري (`--excel` لما `openpyxl` تبقى متثبتة)

### أوامر سريعة من المجلد الرئيسي للحزمة

```sh
# ١) قراءة السجل وبداية فحص مدمج (قراءة فقط)
python3 -B skills/audit-history/scripts/review_history.py start --project acme-store \
  --repo Staff="/path/to/staff" --repo Web="/path/to/web" --web

# ٢) إعادة طباعة ملخص آخر مراجعة بالعربي أو الإنجليزي بدون تسجيل مراجعة جديدة
python3 -B skills/audit-history/scripts/review_history.py summary --project acme-store --lang ar --format html
python3 -B skills/audit-history/scripts/review_history.py summary --project acme-store --lang en --format md

# ٣) تجربة مقارنة أداء API على ملفات المثال المصطنعة بالعربي (في أقل من دقيقة)
python3 -B skills/api-server-performance/scripts/compare_windows.py examples/before.json examples/after.json --lang ar

# ٤) فحص ملف تحليل Android DEX أوفلاين بالعربي
python3 -B skills/android-vitals/scripts/android_vitals.py /path/to/current.json --target 80 --lang ar
```

---

## مقارنة على سجلات Nginx وسيرفر Linux وSQL

```sh
cd skills/api-server-performance
log=/path/to/access.log
work=$(mktemp -d) || exit 1
python3 -B scripts/api_window.py --start 2026-01-01T10:00:00Z --end 2026-01-01T10:05:00Z "$log" > "$work/before.json" &&
python3 -B scripts/api_window.py --start 2026-01-01T10:15:00Z --end 2026-01-01T10:20:00Z "$log" > "$work/after.json" &&
python3 -B scripts/compare_windows.py "$work/before.json" "$work/after.json" --lang ar
```

- الأداة بتقرأ Nginx combined وJSONL وملفات gzip ([دليل القياس](skills/api-server-performance/references/api-server-performance.md)) وتقبل `--routes` للتخصيص ([مثال routes.json](examples/routes.json)).
- لقياس موارد سيرفر لينكس محليًا (في البيئة المصرّح بيها بس): `python3 -B scripts/host_sample.py --path / --interval 1 --samples 5`.
- لقاعدة البيانات: [قالب SQL Server للقراءة](skills/api-server-performance/references/query-store.sql) و[دليل تفسير النتائج](skills/api-server-performance/references/sql-server.md).
- لتوثيق ومواصفات ProjectDocs: [دليل ProjectDocs](skills/audit-history/references/project-spec.md) و[دليل السجل التراكمي](skills/audit-history/references/review-history.md).
- لـAndroid والويب: [دليل Android](skills/android-vitals/references/android-vitals.md) و[قائمة مراجعة W3Schools](skills/codebase-cleanup-audit/references/web-guidance.md).

قبل أي قرار، راجع إن التحسّن ما جاش على حساب صحة الفاتورة أو صلاحيات الفروع أو ظهور البيانات كاملة. أي اقتراح تعديل لازم يبقى معاه طريقة قياس النتيجة ومعيار واضح للرجوع.
