# Role 6: Docs & Integration (التوثيق والتجميع)

> ملف مذاكرة بالمصري. المصطلحات التقنية بالإنجليزي. الدور ده هو اللي لازم يعرف **الموديل كله** أحسن من الكل، لأنه مسؤول عن التجميع.

> **ملحوظة:** المسودة الأولى اتعملت بمساعدة AI (ملف 05). "بتاعتك" هنا يعني الجزء اللي إنت مسؤول تفهمه وتشرحه. ما تقولش إنك كتبت أو اختبرت حاجة بإيدك إلا لو عملت كده فعلًا.

## 1. الدور ده مسؤول عن إيه

يغطي deliverable 1 (Solution document) و3 (Problems faced) ونص deliverable 2 (E-R diagram + relational notation) ودرجة Report & Documentation:
- `docs/01-solution-document.md`: المشكلة، **18 سؤال للعميل مع الـ assumptions**، تعريف كل entity (16)، الـ 20 relationship بجملتين، القرارات D1 لحد D15 والبدائل المرفوضة، الـ derivable columns.
- `docs/02-er-diagrams.md`: conceptual (M:N) وresolved وlogical بـ Mermaid + رسمة الـ lineage.
- `docs/03-relational-model-and-normalization.md`: الموديل المنطقي بالـ notation + normalization لفورمين.
- `docs/04-problems-log.md`: 15 مشكلة من صياغة المسودة ومراجعتها، وقالب فاضي لمشاكلكم.
- `docs/05-citations-and-ai-use.md` و`docs/06-change-request-drill.md`.
- توحيد الأسامي بين كل الملفات (نفس أسامي `sql/01_ddl.sql`).

## 2. قواعد المشروع (من الـ docx، لازم تحفظها)

1. **Client interview:** 10 أسئلة على الأقل + اللي افترضناه. (عندنا 18.)
2. **Surprise change request:** الدكتور بيضيف قاعدة وقت الـ discussion. لازم نقول أنهي entities وrelationships وtables بتتغيّر **قبل** ما نلمس الـ database.
3. **Everything must be explained:** أي نص أو diagram أو SQL من tool أو كتاب أو زميل لازم يتفهم ويتعمله citation. (ملف 05: بنقول إن المسودة اتعملت بمساعدة AI.)

## 3. الـ entities الـ 16 (إيه الـ instance وإيه اللي بيميّزه)

| Entity | الـ instance | بيتميّز بـ |
|---|---|---|
| PERSON | إنسان واحد | `person_id` |
| PLOT | قطعة أرض بحدود واحدة طول فترة ما حدودها ثابتة | `plot_id` (والكود unique) |
| LAND EVENT | مناسبة واحدة اتقسّمت أو اتدمجت فيها أرض | `event_id` |
| PLOT LINEAGE | "كذا م² من الأب بقوا جزء من الابن في الحدث ده" | event + parent + child |
| OWNERSHIP | فترة ملكية شخص لقطعة بنسبة | plot + person + start date |
| SEASON | موسم زراعي | `season_id` |
| TENANCY | إيجار قطعة لمستأجر لموسم | plot + season |
| CROP | نوع محصول | `crop_id` |
| CROP PLAN | المحصول المنوي لقطعة في موسم | plot + season |
| ACTUAL CROP | المحصول الفعلي والحصاد | plot + season |
| INPUT PRODUCT | نوع سماد/مبيد | `product_id` |
| INPUT LOT | دفعة توريد | `lot_id` |
| INPUT APPLICATION | رشّة lot على قطعة في يوم | plot + lot + date |
| CANAL | قناة | `canal_id` |
| IRRIGATION TURN | يوم مياه من قناة لقطعة في أسبوع | canal + year + week + day |
| SOIL SAMPLE | تحليل تربة | `sample_id` |

## 4. قراءة الـ E-R diagram (رموز الكورس)

- `||` = **one and only one** ("must ... one").
- `|o` = zero or one ("may ... one").
- `}|` = one or more ("must ... one or more").
- `}o` = zero or more ("may ... one or more").
- مثال: `PLOT ||--|{ OWNERSHIP` يتقرا: *Each PLOT must be owned through one or more OWNERSHIPs* و*Each OWNERSHIP must be of one and only one PLOT*.

الـ conceptual diagram بيرسم علاقات الـ many-to-many زي ما هي (M1–M7 في ملف 01)، مثلًا: *Each PERSON may own one or more PLOTs; each PLOT must be owned by one or more PERSONs*. والـ resolved diagram بيحلّها بـ intersection entities عشان بتحمل معلومات: OWNERSHIP، TENANCY، CROP PLAN، ACTUAL CROP، INPUT APPLICATION، IRRIGATION TURN، PLOT LINEAGE.

## 5. القرارات D1 لحد D15 (جدول مختصر؛ التفاصيل في ملف 01 قسم 5)

| | القرار | البديل المرفوض |
|---|---|---|
| D1 | نقفل القطعة ونسجل جداد | نعدّل القطعة |
| D2 | جدول lineage | عمود parent في plot |
| D3 | مساحة منقولة | نسبة % |
| D4 | مفيش event_type | عمود split/merge |
| D5 | person واحد | OWNER و FARMER |
| D6 | ownership بفترات | current_owner في plot |
| D7 | tenancy بموسم | تواريخ حرة |
| D8 | plan وactual جدولين | جدول واحد بـ NULLs |
| D9 | محصول واحد في الموسم | crop في المفتاح |
| D10 | iso_year+iso_week | week_start أو جدول week |
| D11 | product → lot → application | اسم المنتج في application |
| D12 | view للقطع في الموسم | جدول مخزّن |
| D13 | مفيش season في application | عمود season |
| D14 | SQLite | PostgreSQL |
| D15 | views لتاريخ الأرض | recursive query لكل نوع |

## 6. الـ derivable columns (نقطة بتتسأل عليها)

**اتشالوا:** `event_type`، `season_id` في application، اسم المالك في ورقة القناة، مجموع الـ yield، مجموع الإيجار.
**اتسابوا بقصد:** `plot.area_m2` للابن (= مجموع الداخل، check C2)، و`registered_on`/`closed_on` (= تاريخ الحدث، check C3). السبب: القطع الأصلية بدون lineage ومحتاجين تاريخ حياة القطعة من صف واحد.

## 7. الـ Normalization (الاتنين) في جملة

- **Form 1 (ورقة الموسم):** مجموعتين متداخلتين → 1NF، `Plot Code/Area` → `PLOT` (2NF)، `Tenant Name` → `PERSON` و`Product Kind` → `INPUT PRODUCT` (3NF)، و`Owner Names` مجموعة مخفية → `OWNERSHIP`. اختيار تصميم: تقسيم tenancy/plan/actual.
- **Form 2 (ورقة القناة):** `Owner Name` شيلناها (حقيقة عن القطعة)، المفتاح `Canal+Year+Week+Turn Day`، مفيش جدول للأسبوع الفاضي.

## 8. المشاكل (اعرفها، بس دي مش مشاكلك الشخصية)

1. مفيش PostgreSQL ولا renderer → SQLite + Mermaid.
2. قاعدة الموسم عدّت قطعة مرتين → `closed_on > start`.
3. ISO week في SQLite وصيغة غلط.
4. مفيش exclusion constraints → triggers.
5. الـ foreign keys مقفولة افتراضيًا → pragma + اختبار.
6. الوصول للأصل بطريقين (diamond) → `SUM(weight)` + self-test.
7. check كان بيعدّي دايمًا → اتصلّح واتعمل له اختبار.
8. triggers كانت على INSERT بس → اتضافت triggers للـ UPDATE وcheck C12.
9. الـ assumptions مش متأكدة (**غير محلولة**).
10. غلطة في الـ runner نفسه.
11. اختبارين كانوا بيعدّوا للسبب الغلط.
12. الـ share trigger كان بيرفض داتا قانونية.
13. Q1 كانت بتعرض محصول القطعة كلها.
14. أسبوع 53 كان بيتقبل في 2025.
15. حالات موعودة مكانتش في الداتا.

**مهم:** لازم تضيفوا مشاكلكم الحقيقية من شغلكم (كل عضو واحدة على الأقل). المطلوب 5 على الأقل، والدكتور هيسأل "إيه اللي اتعلمته".

## 9. قاعدة الـ change request (ملف 06)

الترتيب: (1) القاعدة بجملة، وأنهي assumption بتكسره. (2) الـ entities. (3) الـ relationships (أنهي R). (4) الـ tables. (5) الـ queries والـ checks. (6) الداتا الحالية. (7) وبعدين بس الـ DDL.
أمثلة جاهزة في الملف: intercropping، مستأجرين كتير لقطعة، إيجار بتواريخ حرة، قناة بتدّي قطعتين في اليوم، شيرز كسرية للورثة، وsub-letting.

## 10. نسخة قصيرة من الموديل كله

16 جدول 3NF: الأرض (`plot` بتتقفل، `land_event`, `plot_lineage`)، الناس (`person`, `ownership`, `tenancy`)، الموسم (`season`, `crop`, `crop_plan`, `actual_crop`)، المدخلات (`input_product` → `input_lot` → `input_application`)، المياه والتربة (`canal`, `irrigation_turn`, `soil_sample`). Q1 بتمشي لورا في الـ lineage بـ recursive CTE، Q2 على جدول الأدوار بالسنة والأسبوع، Q3 بتربط tenancy بـ ownership في أول الموسم.

## 11. أسئلة متوقعة

1. **ليه SQLite مش PostgreSQL؟** D14 والمشكلة 1: مفيش server عندنا وSQLite بتشتغل في أي مكان. الثمن: triggers بدل exclusion constraints.
2. **إيه الـ entity اللي تعتبرها أهم؟** PLOT مع PLOT LINEAGE: بدونهم Query 1 مستحيلة.
3. **كام جدول، وكلها 3NF؟** 16. كل عمود non-key بيعتمد على المفتاح كله ولا حاجة غيره. الـ alternate keys (`plot_code`, `lot_code`, `national_id`) مسموح لها تحدد أعمدة تانية.
4. **الجملة بتاعة علاقة OWNERSHIP؟** Each PLOT must be owned through one or more OWNERSHIPs. Each OWNERSHIP must be of one and only one PLOT.
5. **إيه اللي الداتابيز مش بتفرضه؟** "كل قطعة لازم ليها مالك" (check C5/C7) و"المساحات بتتجمع صح" (C1/C2).
6. **لو قطعة اتقسمت في نص موسم؟** assumption 9 وview `v_plot_season`.
7. **مين كتب الكود؟** المسودة بمساعدة AI (ملف 05)، ولازم كل عضو يفهم ويشرح.
8. **إيه اللي كنت تعمله لو عندك عميل حقيقي؟** أتأكد من assumptions 3, 9, 10 قبل أي حاجة.

## 12. تمرين Change Request

**القاعدة:** "كل قطعة ليها مساحة قانونية ومساحة فعلية بعد القياس، وممكن يختلفوا."
- **بتكسر:** assumption 3 (المساحة دايمًا تساوي).
- **Entities:** PLOT ما تتغيّرش. أو لو الفرق مهم: entity جديدة MEASUREMENT.
- **Relationships:** لو entity جديدة: Each PLOT may have one or more MEASUREMENTs.
- **Tables:** عمود `survey_area_m2` في `plot` (لو حقيقة واحدة)، أو جدول `plot_measurement (plot_id*, measured_on, area_m2)` لو عايزين التاريخ.
- **Checks:** C1 وC2 لازم يتعدلوا (المساحة المنقولة مقابل أي مساحة؟).
- **Data:** كل قطعة قديمة `survey_area_m2 = area_m2`.

## 13. جرّب بإيدك

- **اسأل الدكتور عن شكل التسليم:** ملفات Markdown متفرقة ولا document واحد؟ وهل SQLite مقبولة؟

- افتح `docs/02-er-diagrams.md` على GitHub وتأكد إن الـ diagrams بتتعرض.
- اقرا ملف 04 وقول مين المشكلة اللي هتضيفها من عندك.
- اتدرب على قراءة 5 جمل من R1 لـ R20 بصوت عالي.
