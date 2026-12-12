# Role 2: People & Tenancy (الناس والملكية والإيجار)

> ملف مذاكرة بالمصري. المصطلحات التقنية بالإنجليزي. شغّل `python3 scripts/run_all.py` وإنت بتذاكر.

> **ملحوظة:** المسودة الأولى اتعملت بمساعدة AI (ملف 05). "بتاعتك" هنا يعني الجزء اللي إنت مسؤول تفهمه وتشرحه. ما تقولش إنك كتبت أو اختبرت حاجة بإيدك إلا لو عملت كده فعلًا.

## 1. الدور ده مسؤول عن إيه

- الجداول: `person`, `ownership`, `tenancy`.
- الـ triggers: `trg_ownership_no_overlap` و`trg_ownership_share_limit` (+ `trg_tenancy_plot_in_season` مشترك مع Role 3).
- **Query 3 المطلوبة** (مزارعين استأجروا قطعتين من نفس المالك في نفس الموسم)، وQ4 (owner وtenant في نفس الوقت)، وQ12 (إيراد الإيجار لكل مالك).
- الـ checks: C5 (كل قطعة ليها مالك من أول يوم)، C6 (shares = 100)، C7 (مفيش فجوة ملكية).
- القرارات D5, D6, D7.

## 2. الجداول بتاعتك

### `person`
`person_id` PK, `full_name`, `phone`, `national_id` UNIQUE (ممكن NULL).
**فكرة مهمة:** جدول واحد لكل الناس. كونه "مالك" أو "مستأجر" **دور** بيلعبه من خلال `ownership` و`tenancy`، مش نوع شخص. مثال حقيقي من الداتا: `Samir Adel` مالك B12 **وكمان** مستأجر A2 في 4 مواسم.

### `ownership`
`(plot_id*, person_id*, start_date)` PK + `end_date` (آخر يوم ملكية، NULL = لسه) + `share_pct` (1 لحد 100).
- لو شخصين شركاء في قطعة: صفين بنسب (مثال `A1b2`: Karim 60% وDina 40%).
- `end_date` **شامل** (آخر يوم ملك). يعني لو الملكية انتقلت 2026-03-15 النهاية القديمة 2026-03-14.

### `tenancy`
`(plot_id*, season_id*)` PK + `tenant_id*` (بيشاور على `person`) + `rent_egp`.
- ده معناه **مستأجر واحد لكل قطعة في الموسم** (assumption 6). مفتاح الجدول هو اللي بيفرض القاعدة دي.
- لازم القطعة تكون موجودة في الموسم (trigger).

## 3. الجمل بتاعتك

- R1: Each PLOT **must** be owned through **one or more** OWNERSHIPs. / Each OWNERSHIP must be of one and only one PLOT.
- R2: Each PERSON **may** hold one or more OWNERSHIPs. / Each OWNERSHIP must be held by one and only one PERSON.
- R3: Each PLOT **may** be rented through one or more TENANCYs. / Each TENANCY must be for one and only one PLOT.
- R4: Each SEASON may contain one or more TENANCYs. / Each TENANCY must be in one and only one SEASON.
- R5: Each PERSON may be the tenant in one or more TENANCYs. / Each TENANCY must be taken by one and only one PERSON.

الـ "must" في R1 (كل قطعة لازم ليها مالك) مش بيتفرض بـ key، بيتفرض بالـ checks C5 وC7.

## 4. القرارات والبدائل

| القرار | البديل المرفوض | ليه |
|---|---|---|
| **D5** جدول `person` واحد | جدول OWNER وجدول FARMER | شخص واحد ممكن يبقى الاتنين (Samir). جدولين ينسخوا الشخص |
| **D6** `ownership` بفترات و share | عمود `current_owner_id` في `plot` | بيضيّع التاريخ وما بيدعمش الشركاء |
| **D7** `tenancy` بمفتاح قطعة+موسم | إيجار بتاريخ بداية ونهاية حر | الحدوتة بتقول "rented per season". التواريخ الحرة محتاجة overlap rule ومفيش فايدة |

## 5. الـ triggers (اشرحهم سطر بسطر)

```sql
CREATE TRIGGER trg_ownership_no_overlap
BEFORE INSERT ON ownership
WHEN EXISTS (SELECT 1 FROM ownership o
             WHERE o.plot_id = NEW.plot_id AND o.person_id = NEW.person_id
               AND o.start_date <= COALESCE(NEW.end_date, '9999-12-31')
               AND COALESCE(o.end_date, '9999-12-31') >= NEW.start_date)
BEGIN SELECT RAISE(ABORT, '...'); END;
```
- فترتين بيتقاطعوا لو بداية كل واحدة <= نهاية التانية. NULL (لسه) بنحوّله لتاريخ بعيد (`9999-12-31`).
- **ليه trigger؟** SQLite مفيهاش exclusion constraint (PostgreSQL فيها).
- كل trigger ليه نسخة تانية `_upd` على `UPDATE` (من غيرها كان التعديل بيعدّي من كل القواعد: المشكلة 8). في نسخة الـ update بنستثني الصف اللي بيتعدّل (`rowid <> OLD.rowid`).

الـ trigger التاني (`trg_ownership_share_limit`) بيجمع الـ shares **في كل تاريخ ممكن المجموع يزيد عنده** (بداية الصف الجديد، وبداية أي صف تاني جوه فترته)، ولو في أي تاريخ المجموع + الجديد > 100 يرفض. ليه مش بنجمع كل الصفوف المتقاطعة؟ لأن مالك 60% في 2020–21 وتاني 60% من 2022 عمرهم ما اجتمعوا، فتالت بـ 40% طول المدة قانوني (المشكلة 12). والتأكد إن المجموع **بالظبط** 100 بيتم في check C6.

## 6. Query 3 بالتفصيل (المطلوبة)

*"Farmers who rented two plots from the same owner in the same season."*

```sql
SELECT s.season_name, f.full_name AS farmer, o.full_name AS owner,
       COUNT(DISTINCT t.plot_id) AS plots_rented, GROUP_CONCAT(DISTINCT p.plot_code) AS plots
FROM tenancy t
JOIN season s    ON s.season_id = t.season_id
JOIN plot p      ON p.plot_id   = t.plot_id
JOIN ownership w ON w.plot_id   = t.plot_id
                AND w.start_date <= s.start_date
                AND (w.end_date IS NULL OR w.end_date >= s.start_date)   -- المالك أول يوم في الموسم
JOIN person f    ON f.person_id = t.tenant_id
JOIN person o    ON o.person_id = w.person_id
WHERE t.tenant_id <> w.person_id          -- إيجار من نفسك مش إيجار
GROUP BY s.season_id, t.tenant_id, w.person_id
HAVING COUNT(DISTINCT t.plot_id) >= 2;
```
- **"المالك في الموسم"** = المالك يوم أول الموسم (assumption 17). لأن الملكية ممكن تتغيّر في نص الموسم.
- **الشريك (co-owner):** بيتحسب كمالك. القطعة بتتحسب لكل شريك (assumption 18).
- `GROUP BY (موسم، مستأجر، مالك)` وبعدين `HAVING` على عدد القطع.

**النتيجة المتوقعة (7 صفوف، جاية مع المسودة في `scripts/run_all.py`؛ احسبها بنفسك من الداتا، وبعدين بس قول إنك اتأكدت منها):**
| الموسم | المستأجر | المالك |
|---|---|---|
| Winter 2023-24 | Nabil Youssef | Mona Ali (C1+C2) |
| Winter 2023-24 | Tarek Salem | Omar Said (A2+A3) |
| Summer 2024 | Rania Gaber | Hoda Mostafa (B1+B2) |
| Winter 2024-25 | Nabil Youssef | Mona Ali |
| Winter 2025-26 | Nabil Youssef | Mona Ali |
| Winter 2025-26 | Tarek Salem | Karim Fathy (A1b1+A1b2) |
| Summer 2026 | Salma Reda | Dina Farouk (A1b2 [40% co-owner] + D1) |

**حالات سلبية متقصودة (لازم متظهرش):** Ibrahim في Winter 2024-25 استأجر `A1a` (Layla) و`A1b` (Karim): مالكين مختلفين. Hany في Summer 2026 استأجر `A3` (Omar) و`D2` (Dina): مختلفين.

## 7. باقي الـ queries بتاعتك

- **Q4:** `person` اللي ليه صف في `ownership` **وكمان** في `tenancy` (EXISTS مرتين). النتيجة: Samir Adel، يملك قطعة (B12) ومستأجر في 4 مواسم.
- **Q12:** إيراد الإيجار لكل مالك في كل موسم: `SUM(rent_egp * share_pct / 100.0)`. يعني الإيجار بيتوزع على الشركاء بنسبهم.

## 8. الـ checks بتاعتك

- **C5:** كل قطعة ليها ownership بيبدأ يوم تسجيلها.
- **C6:** في كل تاريخ بيبدأ فيه ownership، مجموع الـ share للقطعة = 100.
- **C7:** مفيش فجوة: القطعة ليها مالك أول يوم وفي اليوم اللي قبل ما تتقفل.

## 9. المشاكل المرتبطة

- **المشكلة 4:** مفيش exclusion constraints في SQLite، فاستخدمنا triggers.
- **المشكلة 8:** الـ triggers كانت على INSERT بس (اتحلت).
- **المشكلة 12:** الـ share trigger كان بيرفض داتا قانونية (اتحلت).
- **المشكلة 9:** assumptions غير مؤكدة (قطعة كاملة لمستأجر واحد).

## 10. نسخة قصيرة من الموديل كله

الموديل 16 جدول في 3NF: (1) الأرض: `plot` بتتقفل ومتتعدلش + `land_event` + `plot_lineage`. (2) الناس: `person` واحد + `ownership` بفترات وshare + `tenancy` قطعة+موسم. (3) الموسم: `season`, `crop`, `crop_plan`, `actual_crop`. (4) المدخلات: `input_product` → `input_lot` → `input_application`. (5) المياه والتربة: `canal`, `irrigation_turn` (canal+year+week+day), `soil_sample`. Query 1 بتمشي في الـ lineage، Query 2 بسيطة على الجدول، Query 3 هي بتاعتك.

## 11. أسئلة متوقعة

1. **ليه `tenancy` مفتاحه (plot, season) وليس (plot, season, tenant)؟** عشان نفرض مستأجر واحد. لو العميل قال "أكتر من مستأجر" نضيف tenant للمفتاح (مثال تغيير تحت).
2. **ليه `person` جدول واحد؟** الأدوار بتتداخل (Samir).
3. **إيه اللي بيحصل لو مالك باع في نص الموسم؟** بنستخدم المالك أول يوم في الموسم.
4. **إزاي بتمنع نفس الشخص يملك نفس القطعة مرتين في فترة واحدة؟** trigger. مفيش key يعمل كده.
5. **ليه `end_date` شاملة؟** آخر يوم ملكية. والبداية الجديدة اليوم اللي بعده.
6. **ليه الـ shares بتتجمع 100 في check مش constraint؟** لأنها محتاجة مجموع صفوف.
7. **إيه اللي بيحصل في Q3 لو القطعة ليها شريكين؟** بتتحسب مرة لكل شريك.
8. **ليه `national_id` ممكن يبقى NULL؟** مش دايمًا معروف. UNIQUE في SQLite بيسمح بأكتر من NULL.

## 12. تمرين Change Request

**القاعدة:** "المزارع يقدر يستأجر جزء من القطعة، وممكن أكتر من مزارع في نفس القطعة والموسم."
- **بتكسر:** assumption 6 والقرار D7.
- **Entities:** TENANCY بقت "إيجار جزء من قطعة في موسم لمستأجر". الباقي زي ما هو.
- **Relationships:** R3 وR5 كلمات واحدة، لكن "مستأجر واحد لكل قطعة في الموسم" مبقتش قاعدة.
- **Tables:** `tenancy` PK يبقى `(plot_id, season_id, tenant_id)`، وعمود جديد `area_m2_rented`، وcheck إن مجموع المساحات المؤجرة لا يزيد عن `plot.area_m2`.
- **Queries:** Q3 شغالة، Q12 (الإيجار per row) من غير تغيير.
- **Data:** كل صف قديم ياخد `area_m2_rented` = مساحة قطعته.

## 13. جرّب بإيدك

- أضف `INSERT INTO ownership VALUES (2, 3, '2024-01-01', NULL, 100);` وشوف الـ trigger بيرفض.
- بدّل في `run_all.py` النتيجة المتوقعة لـ Q3 وشوف الاختبار بيفشل.
- حاول تشرح ليه Hany في Summer 2026 مش في نتيجة Q3.
