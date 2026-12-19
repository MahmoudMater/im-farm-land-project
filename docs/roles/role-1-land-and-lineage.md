# Role 1: Land & Lineage (الأرض وتاريخ التقسيم والدمج)

> ملف مذاكرة بالمصري. المصطلحات التقنية بالإنجليزي زي ما هي. كل اللي هنا مبني على الملفات الفعلية في الريبو: `sql/01_ddl.sql`, `sql/02_load_data.sql`, `sql/04_queries.sql`. شغّل `python3 scripts/run_all.py` وإنت بتذاكر عشان تشوف النتايج بنفسك.

> **ملحوظة:** المسودة الأولى اتعملت بمساعدة AI (ملف 05). "بتاعتك" هنا يعني الجزء اللي إنت مسؤول تفهمه وتشرحه. ما تقولش إنك كتبت أو اختبرت حاجة بإيدك إلا لو عملت كده فعلًا.

## 1. الدور ده مسؤول عن إيه (بالمختصر)

الدور ده مسؤول عن **قلب المشروع**: إزاي نمثّل إن قطعة الأرض اتقسمت أو اتدمجت من غير ما نضيّع التاريخ.

- الجداول: `plot`, `land_event`, `plot_lineage` (+ الـ view اسمه `v_plot_season`).
- Query 1 المطلوبة في المشروع (تاريخ المحاصيل للأرض اللي بقت plot P قبل ما تتقسم)، وQ7 (تتبّع lot) وQ13 (التاريخ الكامل للأرض) وQ9 (تاريخ التربة للأرض).
- الـ checks بتاعة الـ lineage: C1 لحد C4، واختبار الـ diamond في `scripts/run_all.py`.
- القرارات D1 لحد D4 وD15 (في `docs/01-solution-document.md`).

## 2. الفكرة الأساسية (احفظها)

> **القطعة عمرها ما بتتعدّل لما حدودها تتغيّر. القديمة بتتقفل (`closed_on`) والجداد بتتسجّل (`registered_on`)، وجدول `plot_lineage` بيقول أنهي مساحة راحت فين.**

مثال من الداتا: القطعة `A1` (8400 م²) اتقسمت في 2024-11-01 بالميراث لـ `A1a` (5000) و`A1b` (3400). بعدها `A1b` اتقسمت لـ `A1b1` (2000) و`A1b2` (1400). وفي 2026-03-15 مشتري اشترى `A1a` و`C1` ودمجهم في `AC` (11000).

## 3. الجداول بتاعتك

### `plot`
| Column | النوع | ليه |
|---|---|---|
| `plot_id` PK | integer | رقم داخلي ثابت |
| `plot_code` UNIQUE | text | الكود اللي الناس بتقراه (`A1b1`) |
| `area_m2` | integer > 0 | المساحة |
| `registered_on` | date | يوم ما القطعة اتسجّلت |
| `closed_on` | date أو NULL | يوم ما اتقفلت. NULL = لسه موجودة. لازم أكبر من `registered_on` |

كل التواريخ ISO (`YYYY-MM-DD`) وفيه CHECK بيتأكد من الشكل (GLOB) ويعمل round trip بـ `julianday` عشان نمنع تاريخ زي 30 فبراير (problem 16).

### `land_event`
حدث واحد قسّم أو دمج أرض: `event_id` PK, `event_date`, `event_reason`, `deed_ref` UNIQUE (رقم العقد، ممكن يبقى NULL).

### `plot_lineage` (الأهم)
`(event_id*, parent_plot_id*, child_plot_id*)` هو الـ PK (3 أعمدة)، وفيه `area_m2_transferred`.
- صف واحد = "كذا م² من القطعة الأب بقوا جزء من القطعة الابن في الحدث ده".
- **Split** = أب واحد وكذا ابن. **Merge** = كذا أب وابن واحد.
- `CHECK (parent_plot_id <> child_plot_id)`.

مثال من الداتا (event 4، الدمج):
```
(4, A1a, AC, 5000)
(4, C1,  AC, 6000)      -> مساحة AC = 11000
```

### الـ view: `v_plot_season`
بيقول القطع الموجودة في كل موسم. القاعدة (assumption 9): القطعة بتنتمي لموسم لو `registered_on <= season.start_date` و(`closed_on IS NULL` أو `closed_on > season.start_date`).
- يعني قطعة اتقفلت في نص الموسم لسه بتحسب للموسم ده كله.
- وقطعة اتسجّلت في نص الموسم أول موسم ليها هو **اللي بعده**.

## 4. الجمل (relationship sentences) بتاعتك

- R6: Each LAND EVENT **must** consist of **one or more** PLOT LINEAGEs. / Each PLOT LINEAGE must belong to **one and only one** LAND EVENT.
- R7: Each PLOT **may** be the parent in **one or more** PLOT LINEAGEs. / Each PLOT LINEAGE must have **one and only one** PLOT as its parent.
- R8: Each PLOT **may** be the child in one or more PLOT LINEAGEs. / Each PLOT LINEAGE must have one and only one PLOT as its child.

(في الرسمة: علاقتين بين `PLOT` و`PLOT_LINEAGE`، واحدة parent وواحدة child.)

## 5. القرارات والبدائل اللي اترفضت (لازم تحفظها)

| القرار | البديل المرفوض | ليه |
|---|---|---|
| **D1** نقفل القطعة القديمة ونسجّل جداد | نعدّل صف القطعة (area/boundary) | التعديل بيمسح التاريخ، وQuery 1 تبقى مستحيلة |
| **D2** `plot_lineage` جدول لوحده | عمود `parent_plot_id` جوه `plot` | الـ merge ليه **أبّين**، والعمود بيشيل قيمة واحدة (repeating group). وكمان كل ربط محتاج مساحته |
| **D3** نخزّن المساحة بالمتر | نخزّن نسبة % | النسبة تتحسب من المساحة، لكن العكس لأ. والمساحة بتخلينا نتأكد إن مفيش أرض ضاعت (C1, C2) |
| **D4** مفيش عمود `event_type` | عمود "split/merge" | derivable: أب واحد وأولاد كتير = split. تخزينه ينسخ المعلومة ويقدر يتخالف |

## 6. الـ checks بتاعتك (`sql/03_checks.sql`)

كلهم لازم يرجعوا **صفر صفوف**:
- **C1:** كل أب اتستهلك بالكامل: مجموع `area_m2_transferred` = مساحة الأب.
- **C2:** كل ابن مفسّر بالكامل: مجموع الداخل له = مساحته.
- **C3:** الأب `closed_on` = تاريخ الحدث، والابن `registered_on` = تاريخ الحدث.
- **C4:** كل قطعة مقفولة هي أب في حدث.

**ليه الـ `area_m2` مخزّنة في `plot` برضو مع إنها تتحسب من الـ lineage؟** قرار واعي (solution doc قسم 7): القطع الأصلية معندهاش lineage، ومحتاجين المساحة منها. ولو حصل اختلاف C2 بيمسكه.

## 7. Query 1 بالتفصيل (المطلوبة في المشروع)

السؤال: *"The crop history of the land that is now plot P, before it was split."*

```sql
WITH RECURSIVE anc(plot_id, weight, fwd_w, depth) AS (
    SELECT plot_id, 1.0, 1.0, 0 FROM plot WHERE plot_code = 'A1b1'     -- نبدأ من القطعة الحالية
    UNION ALL
    SELECT l.parent_plot_id,
           anc.weight * l.area_m2_transferred * 1.0 / c.area_m2,   -- نسبة الأرض اللي جت من الأب
           anc.fwd_w  * l.area_m2_transferred * 1.0 / par.area_m2, -- نسبة الأب اللي بقت في القطعة
           anc.depth + 1
    FROM anc
    JOIN plot_lineage l ON l.child_plot_id = anc.plot_id           -- نمشي لورا: من الابن للأب
    JOIN plot c         ON c.plot_id       = anc.plot_id
    JOIN plot par       ON par.plot_id     = l.parent_plot_id
),
land AS (
    SELECT plot_id, SUM(weight) AS share_of_plot, SUM(fwd_w) AS share_of_source, MIN(depth) AS generations_back
    FROM anc GROUP BY plot_id                                       -- لو وصلنا لنفس الأب بطريقين نجمع
)
SELECT ... FROM land JOIN actual_crop ... ORDER BY season, plot;
```

الشرح:
1. نبدأ بالقطعة الحالية (weight = 1، depth = 0).
2. كل خطوة بنروح لأب: `weight` الجديد = weight الابن × (المساحة اللي اتنقلت ÷ مساحة الابن). يعني بنسبة كام من أرض الابن جت من الأب ده.
3. `GROUP BY plot_id` مع `SUM(weight)`: لو قطعة اتقسمت وبعدين الأجزاء اتدمجت تاني (diamond) هنوصل للأصل بطريقين، فنجمع. من غير كده الأصل يظهر مرتين.
4. بعدين نربط بـ `actual_crop` عشان نجيب المحاصيل.
5. **المحصول بالكيلو:** `yield_whole_source_kg` محصول القطعة القديمة **كلها**. `yield_for_this_land_kg = yield × share_of_source` نصيب أرض القطعة الحالية بس (بفرض إن الإنتاج متوزع بالتساوي). مثال: قمح A1 كان 2369 كجم، لكن A1b1 أخدت 2000 من 8400 م² (0.238)، فنصيبها 564 كجم. خلي بالك من الفرق بين `share_of_plot` (كام من A1b1 جت من A1 = 1.0) و`share_of_source` (كام من A1 بقت A1b1 = 0.238).

**النتيجة المتوقعة لـ `A1b1`** (6 صفوف، جاية مع المسودة في `scripts/run_all.py`؛ احسبها بنفسك من الداتا، وبعدين بس قول إنك اتأكدت منها):
`A1` Wheat (Winter 2023-24) و`A1` Maize (Summer 2024)، بعدين `A1b` Faba Beans و`A1b` Sesame، وبعدين `A1b1` نفسها Wheat وMaize. كلهم share = 1.0.

**Q1b للقطعة `AC`:** 11 صف: `A1a` وأبوها `A1` بنسبة 0.455 (5000÷11000)، و`C1` بنسبة 0.545، و`AC` نفسها Cotton في Summer 2026.

**Q1c للقطعة `F1m`** (اتقسمت واتلمت تاني): `F1` تظهر مرة واحدة بـ share = 1.0، بعدها `F1a` (0.556) و`F1b` (0.444).
**Q1d للقطعة `M1`** (split وmerge في حدث واحد): `G1` (0.833) و`G2` (0.167).

**Q13:** بتستخدم الـ view `v_land_history` (فوق `v_plot_ancestry`) وبتجيب كل حاجة حصلت على الأرض: ملاك، مستأجرين، محاصيل، تسميد، ري، تربة.

## 8. الاختبارات بتاعتك

- **diamond self-test** (`outputs/diamond_selftest.txt`): بيبني قطعة `P0` اتقسمت لـ `X` و`Y` واتدمجوا في `M`. لازم `P0` تظهر **مرة واحدة** بـ share = 1.0 (0.6 + 0.4).
- الداتا كمان فيها diamond حقيقي: `F1` → `F1a`+`F1b` → `F1m` (Q1c).

## 9. المشاكل اللي حصلت في الجزء ده (`docs/04-problems-log.md`)

- **المشكلة 2:** أول قاعدة للـ view عدّت قطعة مرتين (B1/B2 و B12 اتسجلوا في نفس اليوم). الحل: `closed_on > season.start`.
- **المشكلة 6:** خطر الوصول لنفس الأصل بطريقين. الحل: `SUM(weight)` + الـ self-test.

## 10. نسخة قصيرة من الموديل كله (لازم تعرف تشرحه كله)

الموديل 16 جدول في 3NF:
1. **الأرض:** `plot` (بتتقفل ولا بتتعدّل) + `land_event` + `plot_lineage`.
2. **الناس:** `person` واحد (owner وtenant أدوار مش أنواع) + `ownership` (فترات وshare) + `tenancy` (قطعة + موسم).
3. **الموسم:** `season`, `crop`, `crop_plan`, `actual_crop`.
4. **المدخلات:** `input_product` → `input_lot` → `input_application`.
5. **المياه والتربة:** `canal`, `irrigation_turn` (canal + year + week + day), `soil_sample`.
المطلوب 3 queries: Q1 (lineage)، Q2 (canal وweek)، Q3 (tenants بنفس المالك).

## 11. أسئلة متوقعة وإجاباتها

1. **ليه مش بنعدّل القطعة لما تتقسم؟** لأن Query 1 محتاجة القطع القديمة. التعديل بيضيّع التاريخ.
2. **إزاي بتفرّق بين split وmerge من غير عمود؟** نعد: أب واحد وأكتر من ابن = split، والعكس = merge.
3. **لو الحدث فيه جزء من A وجزء من B راحوا لقطعتين جداد؟** الموديل بيسمح (many parents, many children في نفس الـ event)، وعندنا مثال: event 8 (`G1`+`G2` → `M1`+`M2`).
4. **إيه ضمان إن المساحة مضاعتش؟** C1 وC2 (مش constraint على الصف، لأنه محتاج يشوف مجموعة صفوف).
5. **إيه اللي بيمنع قطعة تتحسب مرتين في موسم؟** الـ view والقاعدة `closed_on > season.start`.
6. **الـ PK بتاع plot_lineage ليه 3 أعمدة؟** لأن نفس الأب ممكن يروح لأكتر من ابن في نفس الحدث، ونفس الابن ممكن ييجي من أكتر من أب.
7. **ليه weight بيتضرب في النسبة؟** عشان نعرف أرض القطعة الحالية جت منين، حتى لو مرت بأكتر من جيل.
8. **لو القطعة اتقسمت في نص الموسم؟** القديمة تحتفظ بمحصول الموسم ده والجداد يبدأوا من الموسم اللي بعده.

## 12. تمرين Change Request (دورك)

**القاعدة الجديدة:** "ممكن جزء من قطعة يتباع بدون ما القطعة تتقسم رسميًا" (مثلًا بيع جزء 500 م² من A2).
- **بتكسر:** assumption 3 (المساحة دايمًا بتساوي) وD1.
- **Entities:** LAND EVENT بيتعرّف تاني (حدث بيغيّر الحدود، مش بس تقسيم رسمي). مفيش entity جديدة.
- **Relationships:** نفس R6 لحد R8.
- **جداول:** لو الحدث بيقسم، كل حاجة شغالة: A2 تتقفل وتتسجّل `A2x` (6500) و`A2y` (500) بحدث جديد. مفيش تغيير في الجداول. المطلوب بس **ندخل البيانات**.
- **إيه اللي ممكن يتغيّر:** لو العميل رفض نقفل A2 وعايز يفضل رقمها، لازم نغيّر D1 (نضيف version column على plot).

## 13. جرّب بإيدك

```bash
python3 scripts/run_all.py            # كل حاجة
sqlite3 build/farm.db ".mode column" ".headers on" "SELECT * FROM plot_lineage;"
```
- اقلب Q1a لـ `'A1b2'` وشوف النتيجة (هتلاقي نفس المحاصيل لحد `A1b`، وبعدين Potato وTomato من `A1b2` نفسها).
- بدّل قيمة `area_m2_transferred` في صف واحد واعمل `run_all.py` وشوف مين من C1/C2 بيفشل.
