<div align="center">

![The Plot That Split — Farm Land & Crop History](assets/gifs/00-hero.gif)

# The Plot That Split — Idea 7

**A database for the history of farm land and crops**
E-R Model → 3NF → SQLite Database → Queries → System Design

![tables](https://img.shields.io/badge/tables-16-E9B44C?style=for-the-badge)
![domains](https://img.shields.io/badge/business%20domains-5-5DA9E9?style=for-the-badge)
![normal form](https://img.shields.io/badge/normal%20form-3NF-7BC96F?style=for-the-badge)
![tests](https://img.shields.io/badge/run__all.py-ALL%20GOOD-6EDC82?style=for-the-badge)
![db](https://img.shields.io/badge/SQLite-Python%203%20only-3CC4B7?style=for-the-badge)

*Information Modelling course project · All data is fictional*

</div>

---

## Contents

1. [The Problem](#1--the-problem)
2. [Our Solution](#2--our-solution)
3. [The 16 Tables in 5 Business Domains](#3--the-16-tables-in-5-business-domains)
4. [E-R Diagrams](#4--e-r-diagrams)
5. [Intersection Entities](#5--intersection-entities)
6. [Normalization](#6--normalization)
7. [Design Decisions](#7--design-decisions)
8. [Data Integrity](#8--data-integrity)
9. [Queries](#9--queries)
10. [Running the Project](#10--running-the-project)
11. [Problems and Change Requests](#11--problems-and-change-requests)
12. [Repository Structure](#12--repository-structure)
13. [The Team](#13--the-team)

> **Short on time?** Read in this order: **2 (the idea)** → **3 (the tables)** → **5 (intersection entities)** → **6 (normalization)** → **9 (queries)**. For a plain-language introduction (13 pages): [`docs/Project_Overview.pdf`](docs/Project_Overview.pdf).

### The project in numbers

| | | | |
|:-:|:-:|:-:|:-:|
| **16**<br>tables | **5**<br>business domains | **7**<br>intersection entities | **3NF**<br>every table |
| **3**<br>views | **10**<br>triggers | **12**<br>data-quality checks | **31**<br>constraint tests |
| **14**<br>queries (19 result sets) | **520**<br>sample rows | **17**<br>documented problems | **8**<br>land events in the sample data |

---

## 1 · The Problem

![The Problem](assets/gifs/01-problem.gif)

A farming cooperative manages thousands of land plots. Land does **not** stand still:

- A plot can be **split** between heirs.
- A buyer can **merge** two or more plots into one.
- Each season a plot may be rented to a different farmer, planted with a different crop, watered from a shared canal on a turn schedule, and tested for soil quality.

When the cooperative advises a farmer about a plot **today**, it needs everything that ever happened on **that exact piece of land**, even before its boundaries changed. A plot that exists today may be made from pieces of three older plots.

> **The question the database must answer:**
> *"What grew on the land that is now plot P, before it was split?"* — without losing any information when plots change.

---

## 2 · Our Solution

![Our Solution](assets/gifs/02-solution.gif)

### The core principle

> **A plot is never edited when its boundary changes. The old plot is closed, new plots are registered, and a lineage table records which area went where.**

```mermaid
flowchart LR
    A1["A1 · 8400 m² (closed 2024-11-01)"] -- "5000 m² · event 1" --> A1a["A1a · 5000 m²"]
    A1 -- "3400 m² · event 1" --> A1b["A1b · 3400 m²"]
    A1b -- "2000 m² · event 3" --> A1b1["A1b1 · 2000 m² (current)"]
    A1b -- "1400 m² · event 3" --> A1b2["A1b2 · 1400 m² (current)"]
```

Each arrow is one row in `plot_lineage`. Walking the arrows **backwards** (a recursive query) gives the full history of a piece of land.

### Why not just edit the plot?

| If we edit the plot (`UPDATE plot`) | If we close the old plot and register new ones (our solution) |
|---|---|
| History is destroyed (old area, old boundary) | Every old plot stays exactly as it was, with its whole history |
| A merge has **two parents**; one `parent_plot_id` column cannot hold them | `plot_lineage` holds any number of parents and children |
| No way to prove that no area was lost | We sum the areas and compare them (checks C1, C2) |

### How we got there (method)

1. **The story** → we extracted the nouns = **entity classes** (16 of them).
2. We defined the **relationships** and wrote each one as two sentences (must / may, one / one or more).
3. We found the **many-to-many** relationships and resolved them with **intersection entities** (section 5).
4. We **normalized** two raw forms from UNF to 3NF (section 6).
5. We wrote the **DDL** (tables, keys, constraints, triggers, views) in SQLite.
6. We loaded **sample data with deliberately awkward cases** (diamond merge, split in the middle of a season, co-owners, ...).
7. We wrote **14 queries**, **12 checks** and **31 constraint tests** that prove the model works.

### Key decisions in one line each

- **Area is stored in m²**, not as a percentage (a percentage can be computed from areas, but not the other way round).
- **One `person` table**; owner and tenant are roles played through `ownership` and `tenancy`.
- **No `event_type` column** (split / merge): it is derived by counting parents and children, so no second copy can disagree.
- **The plan (`crop_plan`) and the reality (`actual_crop`) are two separate tables.**

Full details: [`docs/01-solution-document.md`](docs/01-solution-document.md).

---

## 3 · The 16 Tables in 5 Business Domains

![16 Tables, 5 Domains](assets/gifs/03-tables.gif)

| Domain | Tables | Purpose |
|---|---|---|
| 🟨 **Land & Lineage** | `plot`, `land_event`, `plot_lineage` | Managing land and its history |
| 🟦 **People & Tenancy** | `person`, `ownership`, `tenancy` | People, ownership and renting |
| 🟩 **Seasons & Crops** | `season`, `crop`, `crop_plan`, `actual_crop` | Seasons and crops |
| 🟥 **Inputs & Recall** | `input_product`, `input_lot`, `input_application` | Fertilizers and pesticides, and tracing them |
| 💧 **Water & Soil** | `canal`, `irrigation_turn`, `soil_sample` | Irrigation and soil |

**3 + 3 + 4 + 3 + 3 = 16 tables.** Almost everything connects to `plot`: the land is the heart of the model.

```mermaid
flowchart TB
    subgraph LAND["Land & Lineage"]
        plot
        land_event
        plot_lineage
    end
    subgraph PEOPLE["People & Tenancy"]
        person
        ownership
        tenancy
    end
    subgraph SEASONS["Seasons & Crops"]
        season
        crop
        crop_plan
        actual_crop
    end
    subgraph INPUTS["Inputs & Recall"]
        input_product
        input_lot
        input_application
    end
    subgraph WATER["Water & Soil"]
        canal
        irrigation_turn
        soil_sample
    end
    land_event --> plot_lineage
    plot -- "parent / child" --> plot_lineage
    person --> ownership
    plot --> ownership
    person -- "tenant" --> tenancy
    plot --> tenancy
    season --> tenancy
    plot --> crop_plan
    season --> crop_plan
    crop --> crop_plan
    plot --> actual_crop
    season --> actual_crop
    crop --> actual_crop
    input_product --> input_lot
    input_lot --> input_application
    plot --> input_application
    canal --> irrigation_turn
    plot --> irrigation_turn
    plot --> soil_sample
```

### Domain details

#### 🟨 Land & Lineage

| Table | What one row represents | Primary key |
|---|---|---|
| `plot` | One piece of land with one boundary and one area, for as long as that boundary does not change. Has `registered_on` and `closed_on` (NULL = still exists) | `plot_id` (`plot_code` is unique) |
| `land_event` | One occasion on which land was re-divided (inheritance, sale and merge, ...), with the deed reference `deed_ref` | `event_id` |
| `plot_lineage` | "This many m² of the parent plot became part of the child plot in this event" | `(event_id, parent_plot_id, child_plot_id)` |

#### 🟦 People & Tenancy

| Table | What one row represents | Primary key |
|---|---|---|
| `person` | Any human the cooperative knows, whatever role they play (owner, tenant, or both) | `person_id` (`national_id` is unique and may be NULL) |
| `ownership` | One period during which one person owned one plot with one share (co-ownership) | `(plot_id, person_id, start_date)` |
| `tenancy` | The renting of one plot to one tenant for one season, with the rent | `(plot_id, season_id)` |

#### 🟩 Seasons & Crops

| Table | What one row represents | Primary key |
|---|---|---|
| `season` | One growing season (winter 1 Nov–30 Apr, summer 1 May–31 Oct) | `season_id` |
| `crop` | One kind of crop (wheat, rice, ...), spelled once | `crop_id` |
| `crop_plan` | What was **planned** to grow on one plot in one season | `(plot_id, season_id)` |
| `actual_crop` | What was **really sown**, plus sowing date, harvest date and yield in kg | `(plot_id, season_id)` |

#### 🟥 Inputs & Recall

| Table | What one row represents | Primary key |
|---|---|---|
| `input_product` | One kind of fertilizer, compost or pesticide | `product_id` |
| `input_lot` | One delivery batch of a product from a supplier | `lot_id` (`lot_code` is unique) |
| `input_application` | One spreading of one lot on one plot on one date | `(plot_id, lot_id, applied_on)` |

The three levels (product → lot → application) are what make a **recall** possible: if a batch turns out to be bad, we can find every plot that received it.

#### 💧 Water & Soil

| Table | What one row represents | Primary key |
|---|---|---|
| `canal` | One irrigation canal | `canal_id` |
| `irrigation_turn` | One day of water from one canal to one plot in one week | `(canal_id, iso_year, iso_week, turn_day)` |
| `soil_sample` | One soil test of one plot on one date (pH, salinity, organic matter) | `sample_id` (`(plot_id, sampled_on)` is unique) |

---

## 4 · E-R Diagrams

![E-R Diagrams](assets/gifs/04-er.gif)

We drew three levels of diagram (written in Mermaid, with a PNG export of each):

| Level | What it shows | File |
|---|---|---|
| **Conceptual** | Entities and relationships, no columns (many-to-many shown as in the story) | [`er-conceptual.png`](docs/images/er-conceptual.png) |
| **Resolved** | After replacing every M:N with an intersection entity — everything is 1:N | [`er-resolved.png`](docs/images/er-resolved.png) |
| **Logical** | With columns, primary keys and foreign keys | [`er-logical.png`](docs/images/er-logical.png) |

### Logical E-R diagram

![Logical E-R diagram](docs/images/er-logical.png)

### Lineage of the sample plots

![Plot lineage](docs/images/lineage.png)

Full Mermaid source and explanation: [`docs/02-er-diagrams.md`](docs/02-er-diagrams.md).

**How to read a relationship (the two sentences):** `PLOT ||--|{ OWNERSHIP` means
*"each PLOT must be owned through one or more OWNERSHIPs"* and *"each OWNERSHIP must be of one and only one PLOT"*.

---

## 5 · Intersection Entities

![Intersection Entities](assets/gifs/05-intersection.gif)

### What is an intersection entity?

The story contains **many-to-many** relationships (a person can own many plots, and a plot can have many owners). A relational table **cannot represent M:N directly**, so we put a **table in the middle**. Each of its rows is one "link" between the two sides, and the relationship becomes **1:N from each side**.

```mermaid
flowchart LR
    subgraph before["Before: M : N"]
        P1[PERSON] -. "owns (M:N)" .- L1[PLOT]
    end
    subgraph after["After: intersection entity"]
        P2[PERSON] -- "1 : N" --> O((OWNERSHIP)) -- "N : 1" --> L2[PLOT]
    end
    before --> after
```

### Why not just use foreign keys? (3 reasons)

1. **The relationship has facts of its own**: the share in ownership, the rent in a tenancy, the transferred area in lineage. These belong to neither side alone.
2. **Time**: the link happens in a period, a season or on a date, so it must be stored with that date to keep history.
3. **The composite key**: the primary key of the intersection table (for example `plot + season`) is what enforces a business rule (for example one tenant per plot per season).

### The 7 intersection entities

| # | Table | Resolves which M:N | Primary key | Facts it carries |
|---|---|---|---|---|
| 1 | `ownership` | Person ↔ Plot | `(plot_id, person_id, start_date)` | `end_date`, `share_pct` |
| 2 | `tenancy` | Person ↔ Plot (within a Season) | `(plot_id, season_id)` | `tenant_id`, `rent_egp` |
| 3 | `crop_plan` | Crop ↔ Plot (planned) | `(plot_id, season_id)` | `crop_id` |
| 4 | `actual_crop` | Crop ↔ Plot (actual) | `(plot_id, season_id)` | `crop_id`, `sown_on`, `harvested_on`, `yield_kg` |
| 5 | `input_application` | Input Lot ↔ Plot | `(plot_id, lot_id, applied_on)` | `quantity_kg` |
| 6 | `irrigation_turn` | Canal ↔ Plot | `(canal_id, iso_year, iso_week, turn_day)` | `plot_id`, `hours_allotted` |
| 7 | `plot_lineage` | Plot ↔ Plot (through Land Event) | `(event_id, parent_plot_id, child_plot_id)` | `area_m2_transferred` |

### Why we created each one

#### 1) `ownership`
- **Problem:** a plot can have several owners (co-owners) with shares, and ownership changes over time.
- **Solution:** one row per (plot, person, start date) with `share_pct` and `end_date`.
- **Rejected alternative:** a `current_owner_id` column in `plot`, which would lose ownership history and co-ownership (decision D6).
- **Protection:** triggers block overlapping periods for the same person and shares above 100%.

#### 2) `tenancy`
- **Problem:** renting happens **per season**, and the tenant is a `person` (the same table as the owner).
- **Solution:** the key `(plot_id, season_id)` enforces one tenant per plot per season by itself, with no overlap rules needed.
- **The rent** (`rent_egp`) is a fact about "this plot in this season", not about the plot or the person alone.

#### 3) `crop_plan`
- **Problem:** a farmer may plan one crop and plant another, or plant nothing.
- **Solution:** a table for the plan, keyed by `(plot_id, season_id)`, holding `crop_id`.

#### 4) `actual_crop`
- **Why separate from the plan?** Plan and actual are **different facts** (decision D8). In one table, the actual columns (`sown_on`, `harvested_on`, `yield_kg`) would all be NULL together when nothing was planted, and a change of plan must not change what actually happened.
- **Fallow land:** simply has no row in `actual_crop`.

#### 5) `input_application`
- **Problem:** we need a **recall**: a fertilizer batch is bad, which plots received it?
- **Solution:** product → lot → application. Product name and kind depend on the product, not on the application (3NF).
- **The date is part of the key** because the same lot can be spread on the same plot on different days.

#### 6) `irrigation_turn`
- **Problem:** a canal serves one plot per day; a plot can use two canals in the same week (and even two days from the same canal).
- **Solution:** the key is `(canal_id, iso_year, iso_week, turn_day)`. `plot_id` is **not** in the key because the same plot can repeat.
- **Note:** this is the schedule, not measured water use.

#### 7) `plot_lineage`
- **Problem:** a merge has several parents, a split has several children, and every link has its own area.
- **Solution:** one row per (event, parent plot, child plot) plus the transferred area. This table links `plot` **to itself** (a self M:N) through `land_event`.
- **Rejected alternative:** a `parent_plot_id` column inside `plot`, which would be a repeating group and could not hold a merge (decision D2).
- **Protection:** the areas must add up for both parents and children (checks C1, C2).

---

## 6 · Normalization

![Normalization](assets/gifs/06-normalization.gif)

We took **two raw forms** from the story and normalized them from **UNF to 3NF**. Together they cover every important case: nested repeating groups, a hidden repeating group (co-owners), composite keys, partial dependencies, transitive dependencies, and derived data that was removed.

> **The rule we apply:** every non-key column must depend on **the key, the whole key, and nothing but the key**.

### Raw form 1 — the season record sheet

The clerk fills one sheet per season listing, for each plot, the tenant, the planned and actual crop, and the inputs spread.

```
SEASON SHEET (Season Name, Start Date, End Date,
   { Plot Code, Plot Area, Owner Names,
     Tenant Id, Tenant Name, Tenant Phone, Rent,
     Planned Crop, Actual Crop, Sown On, Harvested On, Yield, Total Yield Of Sheet,
     { Lot Code, Product Name, Product Kind, Supplier, Received On, Applied On, Quantity } } )
```

| Step | What we did | Result |
|---|---|---|
| **Tidy-up** (before 1NF) | Removed `Total Yield Of Sheet` (calculated; a query sums it) • Removed `Owner Names` (a hidden repeating group that changes over time; it became `OWNERSHIP`) • Invented identifiers: `Plot Id`, `Season Id`, `Crop Id`, `Lot Id`, `Product Id` | Clean data |
| **1NF** | Removed the **repeating groups** (twice, because they are nested) | `SEASON`, `PLOT SEASON (Season Id + Plot Id)`, `APPLICATION (Plot Id + Lot Code + Applied On)` |
| **2NF** | Removed **partial dependencies**: `Plot Code, Plot Area` depend on `Plot Id` only → `PLOT` • `Product Name, Kind, Supplier, Received On` depend on `Lot Code` only → `INPUT LOT` | + `PLOT`, `INPUT LOT` |
| **3NF** | Removed **transitive dependencies**: `Tenant Name, Phone` depend on `Tenant Id`, which is not the key → `PERSON` • `Product Kind` depends on `Product Name` → `INPUT PRODUCT` | + `PERSON`, `INPUT PRODUCT` |
| **Design choices** (not forced by normalization) | Created `CROP` so a crop is spelled once • Split `PLOT SEASON` into **tenancy / crop_plan / actual_crop**, because each may exist without the others (decision D8) | Final tables |

**Final tables from this form:**
`SEASON`, `PLOT`, `PERSON`, `OWNERSHIP`, `TENANCY`, `CROP`, `CROP_PLAN`, `ACTUAL_CROP`, `INPUT_PRODUCT`, `INPUT_LOT`, `INPUT_APPLICATION`

### Raw form 2 — the canal weekly turn sheet

```
CANAL TURN SHEET (Canal Name, Max Flow, Year, Week,
                  { Turn Day, Plot Code, Plot Area, Owner Name, Hours } )
```

| Step | What we did | Result |
|---|---|---|
| **Tidy-up** | Removed `Owner Name` (a fact about the plot at a date, possibly several owners) • Invented `Canal Id` and `Plot Id` • Split year and week into two columns | — |
| **1NF** | Removed the repeating group. Key = `Canal Id + Year + Week + Turn Day` (not the plot, because one plot can get two days from the same canal) | `SHEET`, `TURN` |
| **2NF** | `Canal Name, Max Flow` depend on `Canal Id` only → `CANAL`. What remains of `SHEET` is only its key, so no table is needed (a week with no turns simply has no rows) | `CANAL`, `TURN` |
| **3NF** | `Plot Code, Plot Area` depend on `Plot Id`, a non-key column → they already live in `PLOT` | `IRRIGATION_TURN` |

**Final tables:** `CANAL`, `IRRIGATION_TURN` (plus `PLOT`, shared with form 1).

### What about tables with no raw form?
`LAND_EVENT`, `PLOT_LINEAGE` and `SOIL_SAMPLE` were found with the **E-R approach** (nouns in the story) and then checked against 3NF.

### Functional dependencies (every left side is a candidate key)

| Table | Functional dependencies |
|---|---|
| `person` | `person_id → full_name, phone, national_id` |
| `plot` | `plot_id → plot_code, area_m2, registered_on, closed_on` |
| `plot_lineage` | `(event_id, parent_plot_id, child_plot_id) → area_m2_transferred` |
| `ownership` | `(plot_id, person_id, start_date) → end_date, share_pct` |
| `tenancy` | `(plot_id, season_id) → tenant_id, rent_egp` |
| `actual_crop` | `(plot_id, season_id) → crop_id, sown_on, harvested_on, yield_kg` |
| `input_lot` | `lot_id → lot_code, product_id, supplier_name, received_on` |
| `irrigation_turn` | `(canal_id, iso_year, iso_week, turn_day) → plot_id, hours_allotted` |

The remaining tables are in [`docs/03-relational-model-and-normalization.md`](docs/03-relational-model-and-normalization.md).

### Questions you may be asked

- **Is `season_kind` a transitive dependency?** No. Seasons do not overlap, so `start_date` is itself a candidate key, and a dependency on a candidate key does not break 3NF.
- **A child plot's area and `registered_on` can be derived from lineage: is it still 3NF?** 3NF looks at dependencies **inside one table**. This redundancy is **between tables**, kept on purpose and guarded by checks C2 and C3.

---

## 7 · Design Decisions

![Design Decisions](assets/gifs/07-decisions.gif)

For every decision: **what we chose, the alternative we rejected, and why.**

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| D1 | Close the old plot and register new ones | Edit the plot row | Editing destroys history and would make Query 1 impossible |
| D2 | `plot_lineage` as its own table | A `parent_plot_id` column in `plot` | A merge has two parents, and each link has its own area |
| D3 | Store transferred area in m² | Store a percentage | A percentage can be computed from areas but not the reverse, and areas let us check nothing was lost |
| D4 | No `event_type` column | A column for split / merge | It is derivable by counting; storing it creates a second copy that can disagree |
| D5 | One `person` table | Separate OWNER and FARMER tables | One person can be both (Samir owns B12 and rents A2) |
| D6 | `ownership` with dates and a share | A `current_owner_id` column | Loses history and co-ownership |
| D7 | `tenancy` keyed by `plot + season` | Free start and end dates | The story says "rented per season"; dates would need an overlap rule for no benefit |
| D8 | `crop_plan` and `actual_crop` as two tables | One table with nullable actual columns | Plan and actual are different facts |
| D11 | Product, lot, application as three tables | Product name on the application | A recall needs the lot, and the name depends on the product (3NF) |
| D12 | A view `v_plot_season` | A stored `plot × season` table | The rule is derivable from plot dates; storage needs maintenance |
| D14 | **SQLite** + Python | PostgreSQL | Runs anywhere without a server. Cost: no exclusion constraints, so we use triggers |
| D15 | History views (`v_plot_ancestry`, `v_land_history`) | A recursive query per kind of history | The full history is more than crops (Query 13) |

The complete list (D1–D15) and the 18 client questions with our assumptions: [`docs/01-solution-document.md`](docs/01-solution-document.md).

---

## 8 · Data Integrity

![Data Integrity](assets/gifs/08-integrity.gif)

Rules that keys alone cannot enforce are covered by **triggers** and **checks**:

| Business rule | Enforced by |
|---|---|
| A plot code is unique | `UNIQUE` on `plot.plot_code` |
| Every foreign key value exists | `PRAGMA foreign_keys = ON` and `REFERENCES` |
| One tenant per plot per season | primary key `(plot_id, season_id)` |
| A canal serves one plot per day | primary key `(canal_id, iso_year, iso_week, turn_day)` |
| The same person does not own a plot twice at once | trigger `trg_ownership_no_overlap` (+ UPDATE version) |
| Co-owner shares do not exceed 100% | trigger `trg_ownership_share_limit` (+ UPDATE version) |
| Tenancy and crops are for plots that exist in that season | triggers `trg_*_plot_in_season` |
| ISO week 53 only in years that have it | `CHECK` on `irrigation_turn` |
| Dates are real dates in ISO format | `CHECK` on 12 date columns |
| Areas add up in a split or merge | checks C1, C2 |

Every trigger exists in an **INSERT** and an **UPDATE** version, so an UPDATE cannot bypass the rule.

### The 12 data-quality checks

| Check | What it verifies |
|---|---|
| C1 | Every parent plot is fully used: transferred area = parent area |
| C2 | Every child plot is fully explained: inbound area = child area |
| C3 | A parent plot is closed on the event date; a child plot is registered on it |
| C4 | Every closed plot is the parent in some land event |
| C5 | Every plot created by an event has an owner from its registration date |
| C6 | Owners' shares add up to 100% |
| C7 | No gap in ownership |
| C8 | Every actual crop is sown inside its own season |
| C9 | Every plot-season has a crop plan |
| C10 | Inputs are applied after the lot was received |
| C11 | A plot is only irrigated, sampled or treated while it exists |
| C12 | Every tenancy, plan and actual crop is for a plot that exists in that season |

---

## 9 · Queries

![Queries](assets/gifs/09-queries.gif)

The first three are **required by the brief** (Q1–Q3); Q4–Q14 are ours. File: [`sql/04_queries.sql`](sql/04_queries.sql) · saved results: [`outputs/query_results.txt`](outputs/query_results.txt).

| Query | What it answers | Type |
|---|---|---|
| **Q1a–Q1d** | Crop history of the land that is now a given plot, **before it was split** (recursive over lineage). Four examples: a plain split, a split-off part later merged with another plot, a split then re-merge (the source plot appears once), and an event that splits and merges at the same time | Required |
| **Q2a–Q2c** | Plots irrigated from a canal in an ISO week. Three examples: plain, a plot served by two canals, and a canal with no turns (zero rows, which is the right answer) | Required |
| **Q3** | Farmers who rented two or more plots from the **same owner** in the same season | Required |
| Q4 | People who are both owner and tenant (one person, two roles) | Extra |
| Q5 | Yield per crop: total kg, area harvested, kg per m² | Extra |
| Q6 | Plan versus reality: plots where the actual crop differs from the plan, or nothing was planted | Extra |
| Q7 | **Recall** trace: which current plots contain land that received a given lot, and how much | Extra |
| Q8 | Soil alerts: latest sample with pH above 8.0 or salinity above 3.0 dS/m | Extra |
| Q9 | Soil history of the land now called A1b1 (samples before the splits count) | Extra |
| Q10 | Plots served by more than one canal in the same week | Extra |
| Q11 | Plots that exist in a season but have no recorded crop (fallow or missing data) | Extra |
| Q12 | Rent income per owner per season (co-owners split it by share) | Extra |
| Q13 | The **full history** of a piece of land: owners, tenants, crops, inputs, water, soil | Extra |
| Q14 | Canals with no irrigation turn at all | Extra |

### Example: Q1a result (history of the land now called A1b1)

| Season | Plot at the time | Generations back | Crop |
|---|---|---|---|
| Winter 2023-24 | A1 | 2 | Wheat |
| Summer 2024 | A1 | 2 | Maize |
| Winter 2024-25 | A1b | 1 | Faba Beans |
| Summer 2025 | A1b | 1 | Sesame |
| Winter 2025-26 | A1b1 | 0 | Wheat |
| Summer 2026 | A1b1 | 0 | Maize |

Plot A1b1 was created in 2025, yet the database knows what grew on its land from 2023. That is exactly the goal of the project.

---

## 10 · Running the Project

![Run it](assets/gifs/10-run.gif)

```bash
python3 scripts/run_all.py      # Python 3 only, nothing to install
```

One command does everything:

1. Rebuilds `build/farm.db` from scratch (DDL + data).
2. Runs the **12 data-quality checks**.
3. Runs the **14 queries** (19 result sets) and compares them with the expected answers.
4. Runs **31 constraint tests** (bad inserts and updates that must be rejected, legal ones that must be accepted).
5. Runs self-tests that prove the checks really catch bad data.
6. Writes everything to [`outputs/`](outputs/).

Expected final line:

```
ALL GOOD
```

> ⚠️ If you run the SQL by hand in a GUI tool, set `PRAGMA foreign_keys = ON` on the connection first. SQLite has foreign keys off by default, per connection, and without it some tests can pass for the wrong reason.

### Sample data size (520 rows)

| Domain | Table : rows |
|---|---|
| Land & Lineage | `plot` 27 · `land_event` 8 · `plot_lineage` 19 |
| People & Tenancy | `person` 20 · `ownership` 28 · `tenancy` 54 |
| Seasons & Crops | `season` 6 · `crop` 12 · `crop_plan` 73 · `actual_crop` 72 |
| Inputs & Recall | `input_product` 7 · `input_lot` 18 · `input_application` 109 |
| Water & Soil | `canal` 5 · `irrigation_turn` 37 · `soil_sample` 25 |

The data contains deliberate **awkward cases**: a merge in the middle of a season, a diamond (a plot split and then joined again), an event that splits and merges at once, co-owners, a plot served by two canals, and fallow land.

---

## 11 · Problems and Change Requests

![Problems and Change Requests](assets/gifs/11-problems.gif)

### Problems we faced (17 documented)

Each entry says what went wrong, why, how we fixed it and what we learned: [`docs/04-problems-log.md`](docs/04-problems-log.md)

| # | Problem |
|---|---|
| 1 | No PostgreSQL and no diagram renderer on the machine → SQLite + Mermaid |
| 2 | The first rule for "which plots exist in a season" counted a plot twice |
| 3 | SQLite has no ISO-week function, and the first formula was wrong |
| 4 | No exclusion constraints in SQLite → triggers to prevent overlaps |
| 5 | Foreign keys are off by default in SQLite |
| 6 | Plot lineage can reach the same ancestor by two paths (the diamond) |
| 7 | A check silently checked nothing |
| 8 | Triggers ran on INSERT only, so an UPDATE bypassed every rule |
| 9 | **Not solved:** nobody confirmed our assumptions (there was no real client) |
| 10–17 | Test-runner failure, tests that passed for the wrong reason, a trigger rejecting legal data, ISO week 53, impossible dates, and more |

### Ready for the change request

At the discussion the instructor will add one new business rule. We rehearsed the **method**: say which entity classes, relationships and tables change **before touching the database**. Example: if a plot may carry two crops in one season (intercropping), the key of `crop_plan` and `actual_crop` becomes `(plot_id, season_id, crop_id)`.

Worked examples in [`docs/06-change-request-drill.md`](docs/06-change-request-drill.md): intercropping · several tenants on one plot · rent with free start and end dates · a canal serving two plots on the same day · heirs' shares as fractions · sub-letting.

---

## 12 · Repository Structure

![Repository Structure](assets/gifs/12-structure.gif)

```
im-farm-land-project/
├── README.md                     ← you are here
├── PROJECT.md                    ← the brief and our checklist
├── ROLES.md                      ← who presents which part
├── sql/
│   ├── 01_ddl.sql                ← tables, keys, constraints, views, triggers
│   ├── 02_load_data.sql          ← sample data with awkward cases
│   ├── 03_checks.sql             ← the 12 data-quality checks
│   └── 04_queries.sql            ← the 14 queries
├── scripts/
│   ├── run_all.py                ← builds and tests everything (ALL GOOD)
│   ├── gen_load_data.py
│   ├── build_overview.py
│   └── build_study_guides.py
├── outputs/                      ← saved results of queries, checks and tests
├── docs/
│   ├── Project_Overview.pdf      ← plain-language introduction (13 pages)
│   ├── 01-solution-document.md   ← problem, assumptions, entities, decisions
│   ├── 02-er-diagrams.md         ← the diagrams (Mermaid) and explanations
│   ├── 03-relational-model-and-normalization.md
│   ├── 04-problems-log.md
│   ├── 05-citations-and-ai-use.md
│   ├── 06-change-request-drill.md
│   ├── images/                   ← PNG of every diagram
│   ├── system-design/            ← the bonus (PDF + DOCX + diagram sources)
│   ├── study-guides/             ← one PDF study guide per member
│   └── roles/                    ← per-role notes
└── build/farm.db                 ← generated when you run run_all.py
```

### The four deliverables and the bonus

| # | What the brief asks for | Where it is |
|---|---|---|
| 1 | Solution document | [`docs/01-solution-document.md`](docs/01-solution-document.md) |
| 2 | Database design (E-R + 3NF + DDL) | [`docs/02-er-diagrams.md`](docs/02-er-diagrams.md) · [`docs/03-relational-model-and-normalization.md`](docs/03-relational-model-and-normalization.md) · [`sql/01_ddl.sql`](sql/01_ddl.sql) |
| 3 | Problems faced | [`docs/04-problems-log.md`](docs/04-problems-log.md) |
| 4 | Data and queries | [`sql/02_load_data.sql`](sql/02_load_data.sql) · [`sql/04_queries.sql`](sql/04_queries.sql) · [`outputs/`](outputs/) |
| Bonus | System design (at most 8 pages) | [`docs/system-design/Idea7_System_Design.pdf`](docs/system-design/Idea7_System_Design.pdf) |

---

<div align="center">

*The Plot That Split — Idea 7 · Information Modelling Project*

</div>