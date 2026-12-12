# E-R diagrams

Notation: the diagrams are written in Mermaid (GitHub draws them in the browser). Mermaid's end symbols match the course notation:

| Mermaid end | Meaning | Course sentence |
|---|---|---|
| `\|\|` | exactly one | "must ... one and only one" |
| `\|o` | zero or one | "may ... one" |
| `}\|` | one or more | "must ... one or more" |
| `}o` | zero or more | "may ... one or more" |

Read each line from the side of the first entity: `PLOT ||--|{ OWNERSHIP` means *each PLOT must be owned through one or more OWNERSHIPs* and *each OWNERSHIP must be of one and only one PLOT*.

PNG exports of all four diagrams are in `docs/images/` ([conceptual](images/er-conceptual.png), [resolved](images/er-resolved.png), [logical](images/er-logical.png), [lineage](images/lineage.png)). The editable versions are in `docs/system-design/diagrams/er/`, one unlocked `.drawio` and one `.xml` per diagram, named `conceptual-er`, `resolved-er`, `logical-er` and `plot-lineage`. The Mermaid listing below is the same model in text form, so the drawing and the listing can be checked against each other.

## 1. Conceptual E-R diagram (entity classes and relationships, no columns)

Many-to-many relationships are drawn as such (sentences M1-M7 in the solution document). SEASON also takes part in renting, planning and growing: a three-way relationship that becomes clear in the resolved diagram below. A LAND EVENT closes old plots and creates new ones.

![Conceptual E-R diagram](images/er-conceptual.png)

```mermaid
erDiagram
    PERSON        }|--o{ PLOT        : "owns"
    PERSON        }o--o{ PLOT        : "rents"
    SEASON        }o--o{ PLOT        : "is when it is rented and cropped"
    CROP          }o--o{ PLOT        : "is planned for"
    CROP          }o--o{ PLOT        : "is grown on"
    LAND_EVENT    |o--|{ PLOT        : "closes"
    LAND_EVENT    |o--|{ PLOT        : "creates"
    PLOT          }o--o{ PLOT        : "is made from"
    INPUT_PRODUCT ||--o{ INPUT_LOT   : "is delivered as"
    INPUT_LOT     }o--o{ PLOT        : "is spread on"
    CANAL         }o--o{ PLOT        : "waters"
    PLOT          ||--o{ SOIL_SAMPLE : "is sampled in"
```

## 2. Resolved E-R diagram (many-to-many replaced by intersection entities)

Each many-to-many relationship carries its own facts, so it becomes an **intersection entity** (OWNERSHIP, TENANCY, CROP PLAN, ACTUAL CROP, INPUT APPLICATION, IRRIGATION TURN, PLOT LINEAGE).

![Resolved E-R diagram](images/er-resolved.png)

```mermaid
erDiagram
    PERSON      ||--o{ OWNERSHIP         : "holds"
    PLOT        ||--|{ OWNERSHIP         : "is owned through"
    PERSON      ||--o{ TENANCY           : "rents as tenant"
    PLOT        ||--o{ TENANCY           : "is rented through"
    SEASON      ||--o{ TENANCY           : "contains"
    LAND_EVENT  ||--|{ PLOT_LINEAGE      : "consists of"
    PLOT        ||--o{ PLOT_LINEAGE      : "is parent in"
    PLOT        ||--o{ PLOT_LINEAGE      : "is child in"
    PLOT        ||--o{ CROP_PLAN         : "is planned through"
    SEASON      ||--o{ CROP_PLAN         : "schedules"
    CROP        ||--o{ CROP_PLAN         : "is planned in"
    PLOT        ||--o{ ACTUAL_CROP       : "carries"
    SEASON      ||--o{ ACTUAL_CROP       : "records"
    CROP        ||--o{ ACTUAL_CROP       : "is grown in"
    INPUT_PRODUCT ||--o{ INPUT_LOT       : "is delivered as"
    INPUT_LOT   ||--o{ INPUT_APPLICATION : "is spread in"
    PLOT        ||--o{ INPUT_APPLICATION : "receives"
    CANAL       ||--o{ IRRIGATION_TURN   : "gives"
    PLOT        ||--o{ IRRIGATION_TURN   : "receives"
    PLOT        ||--o{ SOIL_SAMPLE       : "is sampled in"
```

## 3. Logical E-R diagram (with columns, PK and FK)

![Logical E-R diagram](images/er-logical.png)

```mermaid
erDiagram
    PERSON {
        int person_id PK
        text full_name
        text phone
        text national_id "unique, may be NULL"
    }
    PLOT {
        int plot_id PK
        text plot_code "unique"
        int area_m2
        date registered_on
        date closed_on "NULL = still exists"
    }
    LAND_EVENT {
        int event_id PK
        date event_date
        text event_reason
        text deed_ref "unique, may be NULL"
    }
    PLOT_LINEAGE {
        int event_id PK, FK
        int parent_plot_id PK, FK
        int child_plot_id PK, FK
        int area_m2_transferred
    }
    OWNERSHIP {
        int plot_id PK, FK
        int person_id PK, FK
        date start_date PK
        date end_date "NULL = still owner"
        int share_pct
    }
    SEASON {
        int season_id PK
        text season_name "unique"
        text season_kind
        date start_date "unique"
        date end_date
    }
    TENANCY {
        int plot_id PK, FK
        int season_id PK, FK
        int tenant_id FK
        int rent_egp
    }
    CROP {
        int crop_id PK
        text crop_name "unique"
    }
    CROP_PLAN {
        int plot_id PK, FK
        int season_id PK, FK
        int crop_id FK
    }
    ACTUAL_CROP {
        int plot_id PK, FK
        int season_id PK, FK
        int crop_id FK
        date sown_on
        date harvested_on
        int yield_kg
    }
    INPUT_PRODUCT {
        int product_id PK
        text product_name "unique"
        text product_kind
    }
    INPUT_LOT {
        int lot_id PK
        text lot_code "unique"
        int product_id FK
        text supplier_name
        date received_on
    }
    INPUT_APPLICATION {
        int plot_id PK, FK
        int lot_id PK, FK
        date applied_on PK
        int quantity_kg
    }
    CANAL {
        int canal_id PK
        text canal_name "unique"
        int max_flow_l_s
    }
    IRRIGATION_TURN {
        int canal_id PK, FK
        int iso_year PK
        int iso_week PK
        int turn_day PK
        int plot_id FK
        int hours_allotted
    }
    SOIL_SAMPLE {
        int sample_id PK
        int plot_id FK
        date sampled_on
        real ph
        real salinity_ds_m
        real organic_matter_pct
    }

    PERSON        ||--o{ OWNERSHIP         : "holds"
    PLOT          ||--|{ OWNERSHIP         : "is owned through"
    PERSON        ||--o{ TENANCY           : "rents as tenant"
    PLOT          ||--o{ TENANCY           : "is rented through"
    SEASON        ||--o{ TENANCY           : "contains"
    LAND_EVENT    ||--|{ PLOT_LINEAGE      : "consists of"
    PLOT          ||--o{ PLOT_LINEAGE      : "is parent in"
    PLOT          ||--o{ PLOT_LINEAGE      : "is child in"
    PLOT          ||--o{ CROP_PLAN         : "is planned through"
    SEASON        ||--o{ CROP_PLAN         : "schedules"
    CROP          ||--o{ CROP_PLAN         : "is planned in"
    PLOT          ||--o{ ACTUAL_CROP       : "carries"
    SEASON        ||--o{ ACTUAL_CROP       : "records"
    CROP          ||--o{ ACTUAL_CROP       : "is grown in"
    INPUT_PRODUCT ||--o{ INPUT_LOT         : "is delivered as"
    INPUT_LOT     ||--o{ INPUT_APPLICATION : "is spread in"
    PLOT          ||--o{ INPUT_APPLICATION : "receives"
    CANAL         ||--o{ IRRIGATION_TURN   : "gives"
    PLOT          ||--o{ IRRIGATION_TURN   : "receives"
    PLOT          ||--o{ SOIL_SAMPLE       : "is sampled in"
```

## 4. The lineage in one picture (the sample data)

Each arrow is a row of `plot_lineage`, with the area in m2. Plots in brackets still exist today.

![Plot lineage](images/lineage.png)

```mermaid
flowchart LR
    A1["A1 (8400)"] -- "5000, event 1" --> A1a["A1a (5000)"]
    A1 -- "3400, event 1" --> A1b["A1b (3400)"]
    A1b -- "2000, event 3" --> A1b1["[A1b1] (2000)"]
    A1b -- "1400, event 3" --> A1b2["[A1b2] (1400)"]
    A1a -- "5000, event 4" --> AC["[AC] (11000)"]
    C1["C1 (6000)"] -- "6000, event 4" --> AC
    B1["B1 (4200)"] -- "4200, event 2" --> B12["[B12] (8000)"]
    B2["B2 (3800)"] -- "3800, event 2" --> B12
    E1["E1 (9000)"] -- "4000, event 5" --> E1a["[E1a] (4000)"]
    E1 -- "3000, event 5" --> E1b["[E1b] (3000)"]
    E1 -- "2000, event 5" --> E1c["[E1c] (2000)"]
    F1["F1 (3600)"] -- "2000, event 6" --> F1a["F1a (2000)"]
    F1 -- "1600, event 6" --> F1b["F1b (1600)"]
    F1a -- "2000, event 7" --> F1m["[F1m] (3600)"]
    F1b -- "1600, event 7" --> F1m
    G1["G1 (7000)"] -- "5000, event 8" --> M1["[M1] (6000)"]
    G1 -- "2000, event 8" --> M2["[M2] (5500)"]
    G2["G2 (4500)"] -- "1000, event 8" --> M1
    G2 -- "3500, event 8" --> M2
```

Events: 1 = inheritance split (1 Nov 2024), 2 = merge by a buyer (1 May 2025), 3 = split with a co-owned part (1 Nov 2025), 4 = merge by a buyer in the middle of a season (15 Mar 2026), 5 = split in three (1 Nov 2025), 6 = split (1 Nov 2025), 7 = the two parts joined again (1 May 2026), 8 = two plots re-divided into two others (1 May 2026). A2, A3, C2, D1, D2 never changed.
