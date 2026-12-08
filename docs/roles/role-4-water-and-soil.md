# Role 4: Water & Soil (القنوات والري والتربة)

> ملف مذاكرة بالمصري. المصطلحات التقنية بالإنجليزي. شغّل `python3 scripts/run_all.py` وإنت بتذاكر.

> **ملحوظة:** المسودة الأولى اتعملت بمساعدة AI (ملف 05). "بتاعتك" هنا يعني الجزء اللي إنت مسؤول تفهمه وتشرحه. ما تقولش إنك كتبت أو اختبرت حاجة بإيدك إلا لو عملت كده فعلًا.

## 1. الدور ده مسؤول عن إيه

- الجداول: `canal`, `irrigation_turn`, `soil_sample`.
- **Query 2 المطلوبة** (القطع اللي اتروت من قناة C في أسبوع W) بـ 3 حالات، وQ8 (تنبيهات التربة) وQ10 (قطعة بتشرب من قناتين في نفس الأسبوع).
- **normalization للـ raw form رقم 2** (ورقة جدول القناة الأسبوعي).
- check C11 (قطعة بتتروي أو بتتاخد منها عينة أو بتتسمّد وهي موجودة بس) واختبار الـ check نفسه.
- مشكلة الـ ISO week (المشكلتين 3 و14 في الـ problems log).
- القرار D10.

## 2. الجداول بتاعتك

### `canal`
`canal_id` PK, `canal_name` UNIQUE, `max_flow_l_s` (> 0). 5 قنوات: Nasr Canal, Salam Canal, Bahr Qadim Canal, Tawfiqia Branch، وMahmoudiya Feeder (ملهاش أدوار خالص: Q14).

### `irrigation_turn` (الأهم)
`(canal_id*, iso_year, iso_week, turn_day)` PK + `plot_id*` + `hours_allotted` (1 لحد 24).

- صف واحد = **دور** واحد: قناة معيّنة، أسبوع معيّن، يوم معيّن (1 = الاتنين)، بتدّي مياه لقطعة واحدة.
- **المفتاح هو اللي بيفرض إن القناة بتخدم قطعة واحدة في اليوم** (assumption 13).
- نفس القطعة ممكن تظهر مع قناتين في نفس الأسبوع (مثال: `A3` في أسبوع 21 سنة 2026 مع Nasr وSalam).
- ده جدول **جدول زمني مجدول**، مش قياس فعلي للمياه المستخدمة.

### ليه `iso_year` و`iso_week` عمودين مش تاريخ؟ (D10)
- SQLite مفيهاش دالة ISO week مضمونة. (`%V` في نسخ جديدة بس، و`%W` مش ISO.)
- عمودين integers بنقارنهم بـ `=` مباشرة، فـ Q2 تبقى `WHERE iso_year = 2026 AND iso_week = 21`.
- **البديل المرفوض:** عمود `week_start` (تاريخ الاتنين) أو جدول `week`. محتاجين حساب أو جدول إضافي من غير فايدة.
- رقم الأسبوع لوحده بيتكرر كل سنة، فلازم السنة معاه.

### `soil_sample`
`sample_id` PK, `plot_id*`, `sampled_on`, `ph` (0 لحد 14), `salinity_ds_m` (>= 0), `organic_matter_pct` (0 لحد 100). UNIQUE على `(plot_id, sampled_on)`.
العينة بتتاخد من القطعة **زي ما كانت وقتها**. لو اتقسمت بعد كده، العينة القديمة تفضل على القطعة القديمة، وتاريخ القطعة الحالية بيوصلها عن طريق الـ lineage (Q9).

## 3. الجمل بتاعتك

- R18: Each CANAL **may** have **one or more** IRRIGATION TURNs. / Each IRRIGATION TURN **must** be on **one and only one** CANAL.
- R19: Each PLOT may receive one or more IRRIGATION TURNs. / Each IRRIGATION TURN must be for one and only one PLOT.
- R20: Each PLOT may have one or more SOIL SAMPLEs. / Each SOIL SAMPLE must be taken from one and only one PLOT.

IRRIGATION TURN هو intersection entity بين CANAL وPLOT (علاقة many-to-many بتحمل معلومات: الأسبوع واليوم والساعات).

## 4. Query 2 بالتفصيل (المطلوبة)

*"Plots irrigated from canal C in week W."*

```sql
SELECT t.turn_day, p.plot_code, t.hours_allotted
FROM irrigation_turn t
JOIN canal c ON c.canal_id = t.canal_id
JOIN plot p  ON p.plot_id  = t.plot_id
WHERE c.canal_name = 'Nasr Canal' AND t.iso_year = 2026 AND t.iso_week = 21
ORDER BY t.turn_day;
```
**3 حالات متقصودة:**
| الحالة | القناة | النتيجة المتوقعة (احسبها بنفسك من الداتا قبل ما تعتمد عليها) |
|---|---|---|
| Q2a | Nasr, 2026-W21 | `A1b1` (3س), `A1b2` (2س), `AC` (8س), `A3` (5س) |
| Q2b | Salam, 2026-W21 | `B12` (8س), `A3` (5س): نفس `A3` على قناتين |
| Q2c | Tawfiqia, 2026-W21 | **صفر صفوف**: القناة مفيهاش أدوار الأسبوع ده |

صفر صفوف في Q2c إجابة **صح**، مش خطأ. مفيش جدول "ورقة الأسبوع" لأن الأسبوع من غير أدوار مفيهوش معلومات (شوف الـ normalization تحت).

الأسابيع في الداتا: 2024-W10, 2025-W11, 2025-W30, 2026-W5, 2026-W21 (37 دور). كل أسبوع مختار يتطابق مع قطع موجودة وقتها (C11 بيتأكد).

## 5. Normalization (raw form 2): ورقة القناة الأسبوعية

```
CANAL TURN SHEET (Canal Name, Max Flow, Year, Week,
                  { Turn Day, Plot Code, Plot Area, Owner Name, Hours })
```
1. **Tidy:** `Owner Name` حقيقة عن القطعة في تاريخ معيّن (وممكن أكتر من مالك)، مش عن الدور → شيلها (موجودة في `ownership`). اخترع `Canal Id` و`Plot Id`. افصل السنة عن رقم الأسبوع.
2. **1NF:** جدول `SHEET (Canal Id, Year, Week, Canal Name, Max Flow)` وجدول `TURN (Canal Id*, Year*, Week*, Turn Day, Plot Id, Plot Code, Plot Area, Hours)`. مفتاح TURN: `Canal + Year + Week + Turn Day`. **مش** `Canal + Year + Week + Plot` لأن نفس القناة ممكن تدّي نفس القطعة يومين.
3. **2NF:** `Canal Name` و`Max Flow` بيعتمدوا على `Canal Id` بس → `CANAL`. اللي فاضل في SHEET هو المفتاح بس، فـ **مفيش جدول SHEET**.
4. **3NF:** `Plot Code` و`Plot Area` بيعتمدوا على `Plot Id` (مش مفتاح) → `PLOT` (موجود).

**النتيجة:** `CANAL`, `IRRIGATION_TURN`, `PLOT`. نفس الجداول في الـ DDL.

## 6. باقي الـ queries بتاعتك

- **Q8 (تنبيهات التربة):** القطع **الحالية** (`closed_on IS NULL`) اللي آخر عينة ليها pH > 8.0 أو ملوحة > 3.0. آخر عينة بـ `sampled_on = (SELECT MAX(...))`. النتيجة: `A1b1` (pH 8.1، ملوحة 3.1).
- **Q10:** `GROUP BY plot, year, week HAVING COUNT(DISTINCT canal_id) > 1`. النتيجة: `A3` أسبوع 21 سنة 2026 على Nasr وSalam.
- **Q9** (تاريخ التربة للأرض اللي بقت A1b1): مع Role 1، نفس الـ recursion، بيجيب 4 عينات: A1 مرتين وA1b وA1b1.

## 7. الـ check بتاعك: C11

بيتأكد إن أي دور ري أو عينة تربة أو تسميد حصل والقطعة موجودة (بعد `registered_on` وقبل `closed_on`). الجزء الأصعب: تحويل (سنة، أسبوع ISO) لتاريخ الاتنين:
```sql
date(year || '-01-04',
     '-' || ((CAST(strftime('%w', year || '-01-04') AS INTEGER) + 6) % 7) || ' days',
     '+' || ((week - 1) * 7) || ' days')
```
- 4 يناير دايمًا في الأسبوع 1 (قاعدة ISO).
- `%w` الأحد = 0، فـ `(w + 6) % 7` بيعدّ كام يوم بعد الاتنين.
- **الغلطة اللي كانت في أول نسخة:** `'weekday 1', '-7 days'` بيدّي اتنين غلط لما 4 يناير نفسه اتنين (2021, 2027).

**اختبار الـ check نفسه:** `run_all.py` بيدخّل 3 صفوف غلط (تسميد على A1 بعد قفلها، عينة على A1b1 قبل وجودها، دور لـ AC في 2021) ولازم C11 يجيبهم الـ 3 (`outputs/checks_selftest.txt`). عمرك ما تثق في check شفته بيعدّي بس؛ لازم تشوفه بيفشل.

## 8. المشاكل المرتبطة

- **المشكلة 3:** ISO week وصيغة غلط.
- **المشكلة 14:** أسبوع 53 كان بيتقبل لسنة مفيهاش (2025). دلوقتي `CHECK` بيقبله بس لو 1 يناير أو 31 ديسمبر خميس.
- **المشكلة 7:** check كان فيه شرط `AND 0` بيخليه ما يفشلش أبدًا.

## 9. نسخة قصيرة من الموديل كله

16 جدول 3NF: الأرض (`plot` بتتقفل ومتتعدلش + `land_event` + `plot_lineage`)، الناس (`person` واحد + `ownership` بفترات وshare + `tenancy` قطعة+موسم)، الموسم (`season`, `crop`, `crop_plan`, `actual_crop`)، المدخلات (`input_product` → `input_lot` → `input_application`)، المياه والتربة (`canal`, `irrigation_turn`, `soil_sample`). Query 1 بتمشي لورا في الـ lineage، Query 2 (بتاعتك) استعلام مباشر على الدور، Query 3 مستأجر بنفس المالك.

## 10. أسئلة متوقعة

1. **ليه مفتاح `irrigation_turn` فيه `turn_day`؟** عشان نفس القناة تدّي نفس القطعة أكتر من يوم، ولأن القناة بتخدم قطعة واحدة في اليوم.
2. **ليه السنة والأسبوع عمودين؟** D10 وSQLite مفيهاش ISO week مضمون.
3. **القناة مفيهاش أدوار الأسبوع ده، تجيب إيه؟** صفر صفوف، وده إجابة صح.
4. **القطعة تتروي من قناتين؟** أيوه، صفين بقناتين مختلفين (Q10).
5. **ليه مفيش جدول للأسبوع؟** مفيهوش معلومات غير المفتاح.
6. **عينة تربة اتاخدت من قطعة اتقسمت؟** بتفضل مع القطعة القديمة، والقطعة الجديدة بتوصلها بالـ lineage (Q9).
7. **ليه `salinity_ds_m` و`ph` في نفس الجدول؟** كلهم بيعتمدوا على العينة (`sample_id`)، مفيش transitive dependency.
8. **إيه اللي بيمنع دور ري لقطعة مش موجودة؟** مفيش constraint للتاريخ (الجدول مفيهوش تاريخ)، فـ C11 هو اللي بيمسكها.

## 11. تمرين Change Request

**القاعدة:** "القناة ممكن تدّي قطعتين في نفس اليوم (دور مشترك بالساعات)."
- **بتكسر:** assumption 13.
- **Entities:** IRRIGATION TURN: instance بقى "نصيب قطعة من يوم قناة".
- **Relationships:** R18 وR19 نفس الكلمات.
- **Tables:** مفتاح `irrigation_turn` يضاف له `plot_id` (`canal_id, iso_year, iso_week, turn_day, plot_id`). check إن مجموع ساعات يوم القناة ≤ 24.
- **Queries:** Q2 وQ10 من غير تغيير.
- **Data:** ولا صف يتغيّر.

## 12. جرّب بإيدك

- جرّب `INSERT INTO irrigation_turn VALUES (1, 2026, 21, 1, 2, 4);` وشوف إيه بيحصل (نفس القناة واليوم).
- غيّر Q2a لـ `'Salam Canal'` أسبوع 5 سنة 2026 وتوقّع النتيجة **قبل** ما تشغّلها.
- ارجع لجدول الأسابيع: ليه اخترنا 2024-W10 بالذات؟ (القطعة A1 كانت لسه موجودة.)
