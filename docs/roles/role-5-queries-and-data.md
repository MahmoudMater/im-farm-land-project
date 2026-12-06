# Role 5: Queries & Data (الداتا والـ queries والاختبارات)

> ملف مذاكرة بالمصري. المصطلحات التقنية بالإنجليزي. الأمر الأساسي: `python3 scripts/run_all.py`.

## 1. الدور ده عمل إيه

الـ deliverable رقم 4 في المشروع (Data and queries) + درجة Input/Output & Logging:
- `sql/02_load_data.sql` (الداتا) و`scripts/gen_load_data.py` (اللي بيولّدها).
- `sql/04_queries.sql`: **12 query** (المطلوب 8 على الأقل، منهم 3 إلزامية).
- `scripts/run_all.py`: بيبني الـ database من الصفر، ويشغّل كل حاجة، ويحفظ النتايج في `outputs/`.
- النتايج المتوقعة المكتوبة بإيدينا **قبل** التشغيل، واختبارات الـ constraints، والـ self-tests.

## 2. الداتا (`sql/02_load_data.sql`)

كلها **وهمية**. أعداد الصفوف بعد التحميل:

| الجدول | الصفوف | الجدول | الصفوف |
|---|---|---|---|
| `person` | 16 | `input_application` | 83 |
| `plot` | 15 | `input_lot` | 18 |
| `land_event` | 4 | `irrigation_turn` | 37 |
| `plot_lineage` | 8 | `soil_sample` | 21 |
| `ownership` | 16 | `crop_plan` | 56 |
| `tenancy` | 54 | `actual_crop` | 55 |
| `season` | 6 | `canal` / `crop` / `input_product` | 4 / 12 / 7 |

المطلوب "15 صف على الأقل في الجداول الرئيسية" متحقق (plot 15، person 16، tenancy 54...).

### الحالات الغريبة (awkward cases) اللي في الداتا بقصد

| الحالة | فين |
|---|---|
| قطعة اتقسمت وبعدين جزء منها اتدمج مع قطعة تانية | `A1` → `A1a` → `AC` (مع `C1`) |
| تقسيم من جيلين | `A1` → `A1b` → `A1b1` / `A1b2` |
| دمج في **نص الموسم** (مش على حدّ موسم) | event 4 يوم 2026-03-15 |
| شريكين في ملكية قطعة (60% / 40%) | `A1b2`: Karim وDina |
| شخص مالك ومستأجر | Samir Adel |
| شخص من غير national id / من غير تليفون | Mahmoud Eid / Ibrahim Naguib |
| خطة غير الواقع | A2 وB12 (Summer 2025)، A3 (Winter 2025-26) |
| قطعة ما اتزرعتش | C2 في Summer 2025 |
| محصول فشل (من غير yield) | A1b2 Tomato في Summer 2026 |
| قطعة على قناتين في أسبوع واحد | A3 أسبوع 21 سنة 2026 |
| قناة من غير أدوار في أسبوع | Tawfiqia أسبوع 21 سنة 2026 |
| مستأجر بقطعتين من **مالكين مختلفين** (لازم ما يظهرش في Q3) | Ibrahim في Winter 2024-25 |
| مالك من أول يوم تسجيل قطعة جديدة | كل القطع الجداد (check C5) |

### ليه في generator؟
250 صف من غير غلط نسخ. الـ generator فيه `assert` بيتأكد إن الحدوتة بتطابق قاعدة الموسم (لو غيّرت تاريخ حدث وبقت قطعة في موسم غلط، الـ generator يفشل). **الملف اللي بيتسلّم هو الـ `.sql`**: INSERTs عادية بتتقري.

## 3. الـ 12 query

| # | السؤال | المطلوب؟ |
|---|---|---|
| Q1a, Q1b | تاريخ المحاصيل للأرض اللي بقت `A1b1` / `AC` قبل التقسيم | **أيوه** (Role 1) |
| Q2a, Q2b, Q2c | القطع اللي اتروت من قناة في أسبوع (3 حالات) | **أيوه** (Role 4) |
| Q3 | مزارعين استأجروا قطعتين من نفس المالك في نفس الموسم | **أيوه** (Role 2) |
| Q4 | أشخاص مالكين ومستأجرين | لا |
| Q5 | إنتاجية كل محصول (كجم/م²) | لا |
| Q6 | الخطة مقابل الواقع | لا |
| Q7 | تتبّع lot للقطع الحالية (recall) | لا |
| Q8 | تنبيهات التربة | لا |
| Q9 | تاريخ التربة للأرض الحالية | لا |
| Q10 | قطع بتتروي من أكتر من قناة | لا |
| Q11 | قطع من غير محصول مسجّل | لا |
| Q12 | إيراد الإيجار لكل مالك لكل موسم | لا |

(Q1a+Q1b = 2، Q2a-c = 3 → الملف فيه 15 كتلة، 12 سؤال مختلف. المطلوب 8 على الأقل ✔.)

كل query ليها `-- @Qx` وعنوان فوقها؛ الـ runner بيقسم الملف عند العلامات دي.

## 4. اختبار الصحة: النتايج المتوقعة اتكتبت **بإيدينا قبل التشغيل**

في `scripts/run_all.py` القاموس `EXPECTED` فيه الصفوف المتوقعة لـ Q1a, Q1b, Q2a, Q2b, Q2c, Q3, Q4, Q6, Q10, Q11. الحساب اتعمل يدويًا من الـ sample data (مثلًا Q3: 7 صفوف) **قبل** ما نبص على نتيجة الـ query. بعدين `run_all.py` بيقارن، وبيطلّع `outputs/expected_vs_actual.txt` بـ `PASS/FAIL`.
**ليه ده مهم؟** "الـ query اشتغلت" مش دليل. لازم تعرف الإجابة الصح من غير الـ query.

## 5. اختبارات الـ constraints (`outputs/constraint_tests.txt`)

14 محاولة إدخال غلط، **كلهم لازم يترفضوا**:
foreign key (مستأجر مش موجود)، primary key (مستأجرين لنفس القطعة والموسم)، trigger تداخل ملكية، trigger شيرز > 100%، tenancy لقطعة مقفولة، crop plan لقطعة لسه ما اتسجلتش، تاريخ 30 فبراير، مساحة 0، قطعة أب لنفسها، pH = 15، حصاد قبل الزرع، قناة بتدّي قطعتين نفس اليوم، موسم نهايته قبل بدايته، كودين متطابقين لقطعتين. + اختبار ضابط: +1% على قطعة ملكها 100% مرفوض.

## 6. الـ self-tests

- **diamond** (Role 1) في `outputs/diamond_selftest.txt`.
- **C11** على داتا غلط (Role 4) في `outputs/checks_selftest.txt`.

## 7. الـ outputs (Input/Output & Logging = درجة)

| الملف | فيه إيه |
|---|---|
| `outputs/query_results.txt` | نتيجة كل query بالجدول |
| `outputs/checks.txt` | C1 لحد C11: كلهم PASS |
| `outputs/expected_vs_actual.txt` | المقارنة |
| `outputs/constraint_tests.txt` | محاولات الإدخال الغلط |
| `outputs/diamond_selftest.txt` / `outputs/checks_selftest.txt` | اختبارات الاختبارات |

## 8. إزاي تشغّل

```bash
python3 scripts/run_all.py
```
- بيمسح `build/farm.db` وبيبنيه من `sql/01_ddl.sql` + `sql/02_load_data.sql`.
- بيرجع exit code 1 لو أي حاجة اختلفت.
- لو عايز تشتغل بإيدك: `sqlite3 build/farm.db` (ولازم `PRAGMA foreign_keys = ON;` في كل جلسة).
- لتغيير الداتا: عدّل `scripts/gen_load_data.py` وشغّل `python3 scripts/gen_load_data.py` وبعدين `run_all.py`.

## 9. المشاكل المرتبطة

- **المشكلة 5:** الـ foreign keys مقفولة افتراضيًا في SQLite.
- **المشكلة 7:** check كان بيعدّي دايمًا.
- **المشكلة 10:** الـ runner نفسه فيه غلطة (regex) في أول تشغيل.

## 10. نسخة قصيرة من الموديل كله

16 جدول 3NF: الأرض (`plot` بتتقفل ومتتعدلش + `land_event` + `plot_lineage`)، الناس (`person` + `ownership` + `tenancy`)، الموسم (`season`, `crop`, `crop_plan`, `actual_crop`)، المدخلات (`input_product` → `input_lot` → `input_application`)، المياه والتربة (`canal`, `irrigation_turn`, `soil_sample`). المطلوب: Q1 (lineage recursive)، Q2 (canal+week)، Q3 (مستأجر+مالك+موسم).

## 11. أسئلة متوقعة

1. **إزاي عرفت إن Q3 صح؟** حسبت الـ 7 صفوف يدويًا من الـ tenancy والـ ownership قبل التشغيل، وقارنت.
2. **إيه الحالات اللي بتتأكد إن Q3 مش بتجيب غلط؟** Ibrahim (مالكين مختلفين) وHany (Summer 2026) ما بيظهروش.
3. **لو الداتا اتغيّرت؟** نعدّل الـ generator و`EXPECTED` ونعيد التشغيل.
4. **ليه فيه أكتر من query للمطلوبات؟** عشان نغطي حالات (قناة بقطعتين، قناة فاضية).
5. **إيه الفرق بين check وconstraint؟** الـ constraint على الصف وقت الإدخال، والـ check على مجموعة صفوف بعد التحميل (مجموع المساحات).
6. **ليه الـ foreign keys في SQLite محتاجة pragma؟** مقفولة افتراضيًا لأسباب توافقية.
7. **إزاي تضيف query جديدة؟** تحط `-- @Q13 العنوان` وبعدها الـ SQL، وتشغّل `run_all.py`، وتضيف النتيجة المتوقعة في `EXPECTED`.
8. **لو سألك مين اللي كتب الداتا؟** وهمية، متولّدة بـ generator (مذكور في `docs/05-citations-and-ai-use.md`).

## 12. تمرين Change Request

**القاعدة:** "كل مزارع لازم يتسجّل له رقم قومي (NOT NULL)."
- **Entities/relationships:** مفيش تغيير.
- **Tables:** `person.national_id` يبقى NOT NULL. الصف `Mahmoud Eid` عنده NULL، فلازم نملأه أو نرفض التغيير.
- **Data:** تعديل صف واحد. **Queries:** مفيش.
- ده مثال على تغيير بسيط: بيمس عمود واحد. (مقارنة: تغيير مفتاح `tenancy` بيمس جداول وqueries.)

## 13. جرّب بإيدك

- شغّل `python3 scripts/run_all.py` وافتح `outputs/query_results.txt` وراجع Q3 يدويًا.
- كسّر بيانات: غيّر `area_m2_transferred` لصف في الـ generator وشوف أنهي check بيفشل.
