# Team and the split of the work

Six members, **no leader**: every member has the same kind of share — one business area of the core model (its tables, rules, queries and checks), one service and one design pattern of the bonus, one more part of the bonus, their entries in the problems log and one change-request example. Part of the grade (5 of 15, plus the bonus defence) is individual, so each member defends their own part alone **and** can explain the whole model.

| Member | Core area | Required query | Bonus |
|---|---|---|---|
| Mohamed Ibrahim | Land & Lineage | Q1 | Land Registry service · Strategy + Factory Method · the critical flow |
| Mahmoud Matter | People, Ownership & Tenancy | Q3 | Tenure service · API Gateway · roles and security |
| Sarah Mahmoud | Seasons & Crops | — | Agronomy service · Observer · the events on the bus |
| Mariam Mohamed | Inputs, Recall & Sample Data | — | Inputs & Recall service · Repository · the synchronous calls |
| Radwa Yousry | Water & Soil | Q2 | Water & Soil service · Database per Service · the architecture diagram |
| Mohamed Salah | Model Integrity & Testing | — | Land History service · State · table ownership and the cross-service query |

## Details

### Mohamed Ibrahim — Land & Lineage
- **Tables:** `plot`, `land_event`, `plot_lineage`; view `v_plot_ancestry`.
- **Queries / checks:** Q1a–Q1d (required Query 1); checks C1–C4.
- **Documents:** assumptions 1–4, decisions D1–D4, the lineage diagram.
- **Problems log:** 6 (diamond), 13 (Query 1 yields).
- **Change request:** example 5 (inheritance shares as fractions).
- **Bonus:** Land Registry service; Strategy + Factory Method (split / merge / re-divide); §5 critical flow and the "service down" table.

### Mahmoud Matter — People, Ownership & Tenancy
- **Tables:** `person`, `ownership`, `tenancy`; the four ownership triggers.
- **Queries / checks:** Q3 (required), Q4, Q12; checks C5–C7.
- **Documents:** assumptions 5–7 and 15–18, decisions D5–D7.
- **Problems log:** 4, 8, 11, 12.
- **Change request:** example 2 (several tenants on one plot).
- **Bonus:** Tenure service; API Gateway; §6 roles and security.

### Sarah Mahmoud — Seasons & Crops
- **Tables:** `season`, `crop`, `crop_plan`, `actual_crop`; view `v_plot_season`; the six plot-in-season triggers.
- **Queries / checks:** Q5, Q6, Q11; checks C8, C9, C12.
- **Documents:** assumptions 8–11, decisions D8, D9, D12; normalization of raw form 1 (season record sheet).
- **Problems log:** 2, 9, 17.
- **Change request:** example 1 (intercropping).
- **Bonus:** Agronomy service; Observer; Table 4 (events) and §3.2 (the `season_plot` projection).

### Mariam Mohamed — Inputs, Recall & Sample Data
- **Tables:** `input_product`, `input_lot`, `input_application`; view `v_land_history`.
- **Queries / checks:** Q7 (recall trace), Q13 (full history of a piece of land); check C10; the data generator `scripts/gen_load_data.py` and its awkward cases.
- **Documents:** assumption 12, decisions D11, D13, D15.
- **Problems log:** 5, 7, 10.
- **Change request:** example 6 (sub-letting).
- **Bonus:** Inputs & Recall service; Repository; Table 3 (synchronous calls) and the outbox.

### Radwa Yousry — Water & Soil
- **Tables:** `canal`, `irrigation_turn`, `soil_sample`.
- **Queries / checks:** Q2a–Q2c (required Query 2), Q8, Q9, Q10, Q14; check C11.
- **Documents:** assumptions 13–14, decision D10; normalization of raw form 2 (canal weekly turn sheet).
- **Problems log:** 3, 14.
- **Change request:** example 4 (shared canal turn).
- **Bonus:** Water & Soil service; Database per Service; §2 architecture diagram (gateway, bus, cache, external systems).

### Mohamed Salah — Model Integrity & Testing
- **Owns:** the E-R diagrams (conceptual, resolved, logical), the relationship sentences M1–M7 and R1–R20, the logical model and functional-dependency table (3NF), the date `CHECK`s, the runner `scripts/run_all.py` and `outputs/`.
- **Documents:** decision D14 (SQLite), section 7 of the solution document (derivable columns), citations.
- **Problems log:** 1, 15, 16.
- **Change request:** the 7-step method and example 3 (rent on any dates).
- **Bonus:** Land History service; State (plot life cycle); §1 table ownership and §3.1 (Query 1 across two services).

## Shared duties (everyone, equally)
- Review the whole E-R diagram and the DDL; anyone may be asked about any table.
- Run `python3 scripts/run_all.py` and read the outputs of your queries.
- In the change-request drill, any member may be asked first; use the 7-step method.

Each member has a study PDF in [`docs/study-guides/`](docs/study-guides/) with their part in depth, the whole model in short, and likely discussion questions with answers.
