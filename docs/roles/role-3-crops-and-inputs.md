# Role 3: Crops & Inputs (المواسم والمحاصيل والمدخلات)

> ملف مذاكرة بالمصري. المصطلحات التقنية بالإنجليزي. شغّل `python3 scripts/run_all.py` وإنت بتذاكر.

> **ملحوظة:** المسودة الأولى اتعملت بمساعدة AI (ملف 05). "بتاعتك" هنا يعني الجزء اللي إنت مسؤول تفهمه وتشرحه. ما تقولش إنك كتبت أو اختبرت حاجة بإيدك إلا لو عملت كده فعلًا.

## 1. الدور ده مسؤول عن إيه

- الجداول: `season`, `crop`, `crop_plan`, `actual_crop`, `input_product`, `input_lot`, `input_application`.
- **normalization للـ raw form رقم 1** (ورقة الموسم: `docs/03-relational-model-and-normalization.md` قسم 2).
- Q5 (الإنتاجية لكل محصول)، Q6 (الخطة مقابل الواقع)، Q11 (قطع من غير محصول)، وساعد في Q7 (تتبّع lot).
- الـ checks: C8, C9, C10, C12.
- القرارات D8, D9, D11, D13.

## 2. الجداول بتاعتك

### `season`
`season_id` PK, `season_name` UNIQUE (`Summer 2026`), `season_kind` (WINTER/SUMMER), `start_date`, `end_date` (`end > start`).
المواسم اتنين في السنة: الشتوي 1 نوفمبر لـ 30 أبريل، والصيفي 1 مايو لـ 31 أكتوبر. مفيش تداخل.

### `crop`
`crop_id` PK, `crop_name` UNIQUE. (12 محصول.)

### `crop_plan` و`actual_crop`
- `crop_plan (plot_id*, season_id*, crop_id*)`: **اللي كان ناوي يزرعه**.
- `actual_crop (plot_id*, season_id*, crop_id*, sown_on, harvested_on, yield_kg)`: **اللي اتزرع فعلًا**.
- المفتاح في الاتنين `(plot_id, season_id)`: محصول واحد لكل قطعة في الموسم (assumption 10).
- `harvested_on` و`yield_kg` ممكن NULL (لسه ما اتحصدش أو المحصول فشل). مثال: `A1b2` Tomato في Summer 2026 yield = NULL.
- `CHECK (harvested_on >= sown_on)`، `yield_kg >= 0`.

### المدخلات: 3 مستويات
- `input_product (product_id, product_name UNIQUE, product_kind)`: النوع (Urea، Compost).
- `input_lot (lot_id, lot_code UNIQUE, product_id*, supplier_name, received_on)`: دفعة توريد معيّنة.
- `input_application (plot_id*, lot_id*, applied_on) PK + quantity_kg`: رشّة واحدة للـ lot على قطعة في يوم.

ده شبه فكرة الـ recall: لو lot طلع ملوّث، نعرف راح على أنهي قطع.

## 3. الجمل بتاعتك

- R9/R10/R11: Each PLOT / SEASON / CROP **may** have/be in **one or more** CROP PLANs. / Each CROP PLAN **must** be for **one and only one** PLOT, SEASON, CROP.
- R12/R13/R14: نفس الشيء لـ ACTUAL CROP.
- R15: Each INPUT PRODUCT may be delivered in one or more INPUT LOTs. / Each INPUT LOT must be of one and only one INPUT PRODUCT.
- R16: Each INPUT LOT may be spread in one or more INPUT APPLICATIONs. / Each INPUT APPLICATION must use one and only one INPUT LOT.
- R17: Each PLOT may receive one or more INPUT APPLICATIONs. / Each INPUT APPLICATION must be on one and only one PLOT.

## 4. القرارات والبدائل

| القرار | البديل المرفوض | ليه |
|---|---|---|
| **D8** جدولين: plan وactual | جدول واحد فيه actual أعمدة NULL | الخطة والواقع حقيقتين مختلفتين. أعمدة actual كلها NULL مع بعض لو مفيش زرع. تغيير الخطة مش بيغيّر الواقع |
| **D9** المفتاح plot+season | المفتاح فيه crop كمان | يطابق assumption 10، ويخلي change request الـ intercropping تمرين حقيقي |
| **D11** product → lot → application | اسم المنتج في application | الـ lot هو اللي بيحتاجه الـ recall. اسم المنتج بيعتمد على product مش على application (3NF) |
| **D13** مفيش `season_id` في application | عمود season في application | derivable من التاريخ |

## 5. الـ Normalization (raw form 1) بالمختصر

الفورمة (UNF) فيها مجموعتين متداخلتين: قطع جوه الموسم، ومدخلات جوه القطعة.

1. **Tidy:** شيل `Total Yield` (calculated). `Owner Names` مجموعة مخفية (شركاء) وبتتغيّر مع الزمن → تروح لـ `ownership`. اخترع identifiers (`Plot Id`...). شيل `Season Id` من المدخلات (derivable).
2. **1NF:** فكّ التداخل مرتين → `SEASON`, `PLOT SEASON (Season Id, Plot Id ...)`, `APPLICATION (Plot Id, Lot Code, Applied On ...)`.
3. **2NF:** `Plot Code/Area` بتعتمد على `Plot Id` بس → `PLOT`. بيانات الـ lot بتعتمد على `Lot Code` بس → `INPUT LOT`.
4. **3NF:** `Tenant Name/Phone` بتعتمد على `Tenant Id` → `PERSON`. `Product Kind` بتعتمد على `Product Name` → `INPUT PRODUCT`.
5. **اختيارات تصميم مش من الـ normalization:** (أ) جدول `CROP`: مفيش عمود بيعتمد على اسم المحصول، فمش transitive dependency؛ إحنا اخترعنا identifier عشان الاسم يتكتب مرة واحدة. (ب) تقسيم `PLOT SEASON` لـ tenancy وplan وactual (D8).

التفاصيل الكاملة وكل الخطوات في `docs/03-relational-model-and-normalization.md`.

## 6. الـ queries بتاعتك

**Q5 (الإنتاجية):** `SUM(yield_kg) / SUM(area_m2)` لكل محصول، من غير المحاصيل الفاشلة (`yield_kg IS NOT NULL`). النتيجة: Sugar Beet في الأول (3.93 كجم/م²) وSesame في الآخر (0.08).

**Q6 (الخطة مقابل الواقع):**
```sql
FROM crop_plan cp ...
LEFT JOIN actual_crop a ON a.plot_id = cp.plot_id AND a.season_id = cp.season_id
WHERE a.crop_id IS NULL OR a.crop_id <> cp.crop_id
```
- `LEFT JOIN` عشان الخطة اللي ملهاش واقع تظهر.
- **المتوقع (4 صفوف):** A2 وB12 في Summer 2025 (خطة Maize، واقع Rice)، وC2 Summer 2025 (خطة Sesame، ما اتزرعش)، وA3 في Winter 2025-26 (Wheat → Sugar Beet).

**Q11:** القطع الموجودة في الموسم (من الـ view) من غير صف في `actual_crop`. المتوقع صف واحد: C2 Summer 2025.

**Q7 (recall):** أنهي **قطع حالية** فيها أرض اتحط عليها الـ lot `LOT-S3-1`، وكام متر؟ بنمشي لورا من كل قطعة حالية ونقف عند أول قطعة اتسمّدت، ونضرب النسبة × المساحة. النتيجة: `A2, A3, D1, D2` كاملين، و`AC` فيها **6000 من 11000 م² بس** (الجزء اللي جاي من `C1`).

## 7. الـ checks بتاعتك

- **C8:** كل محصول فعلي متزرع جوه موسمه (تاريخ الزراعة بين بداية ونهاية الموسم). الأرض البور مش غلط، بيطلعها Q6 وQ11.
- **C9:** كل قطعة في موسم (من الـ view) ليها خطة.
- **C12:** كل tenancy وplan وactual لقطعة موجودة فعلًا في الموسم ده (بيمسك الصفوف اللي تبقى غلط لو تاريخ قطعة اتغيّر بعدين، لأن الـ triggers مش بتراقب جدول `plot`).
- **C10:** المدخلات بتتحط **بعد** وصول الـ lot (`applied_on >= received_on`).

## 8. المشاكل المرتبطة

- **المشكلة 2:** قاعدة "القطعة موجودة في الموسم" عدّت قطعة مرتين في أول نسخة.
- **المشكلة 13:** Q1 وQ7 كانوا بيدّوا رقم القطعة كلها لجزء منها (اتحلت).
- **المشكلة 9:** assumption 10 (محصول واحد) غير مؤكّد.

## 9. نسخة قصيرة من الموديل كله

16 جدول 3NF: الأرض (`plot` بتتقفل، `land_event`, `plot_lineage`)، الناس (`person`, `ownership` بفترات وshare, `tenancy` قطعة+موسم)، الموسم (`season`, `crop`, `crop_plan`, `actual_crop`)، المدخلات (`input_product` → `input_lot` → `input_application`)، المياه والتربة (`canal`, `irrigation_turn`, `soil_sample`). المطلوب: Q1 lineage بـ recursive CTE، Q2 canal+week، Q3 مستأجر+مالك+موسم.

## 10. أسئلة متوقعة

1. **ليه plan وactual جدولين؟** D8: حقيقتين مختلفتين، والـ actual اختياري.
2. **إيه الفرق بين crop plan وactual في الداتا؟** Q6 (3 اختلافات + 1 قطعة ما اتزرعتش).
3. **ليه المفتاح (plot, season) مش (plot, season, crop)؟** assumption 10.
4. **ليه `yield_kg` ممكن NULL؟** لسه ما اتحصدش أو فشل (A1b2 Tomato).
5. **ليه مفيش `season_id` في `input_application`؟** derivable من التاريخ (بس لازم القطعة تكون موجودة وقتها).
6. **إزاي تعمل recall لـ lot؟** Q7: من القطع الحالية نمشي لورا في الـ lineage لحد القطع اللي اتحط عليها الـ lot، ونحسب المساحة المتأثرة.
7. **ليه المنتج واللوت جدولين؟** `product_kind` بيتحدد بالمنتج (transitive dependency لو في lot).
8. **ليه `supplier_name` نص في lot مش جدول؟** معندناش حاجة تانية عن المورّد. لو العميل طلب تليفون وعنوان نعمل `supplier`.

## 11. تمرين Change Request

**القاعدة:** "القطعة ممكن تزرع محصولين في نفس الموسم (intercropping)."
- **بتكسر:** assumption 10 وD9.
- **Entities:** CROP PLAN وACTUAL CROP: instance بقى "محصول على جزء من قطعة في موسم" ويتميّز بـ plot+season+crop.
- **Relationships:** R9 وR12 كلماتهم نفسها. الـ "one or more" بقى بيتستخدم فعلًا.
- **Tables:** المفتاح في `crop_plan` و`actual_crop` يبقى `(plot_id, season_id, crop_id)`. عمود جديد `area_share_pct` مع check إن مجموعه ≤ 100.
- **Queries:** Q5 (الإنتاجية بالمساحة المغطاة)، Q6 وQ11 وC9 (المقارنة per crop).
- **Data:** كل صف قديم ياخد `area_share_pct = 100`.
- الـ SQL الكامل في `docs/06-change-request-drill.md`.

## 12. جرّب بإيدك

- شغّل Q6 وغيّر الخطة لـ A2 في الـ generator وشوف الاختبار المتوقع بيفشل.
- حاول تضيف صف `crop_plan` لقطعة `AC` في Winter 2025-26: الـ trigger هيرفضه لأن AC متسجلة بعد بداية الموسم.
