# Logical model (relational notation, 3NF) and normalization

Notation as taught in Sections 4 and 5: `TABLE (key columns, other columns)`; the primary key columns come first and are underlined; `*` marks a foreign key; braces `{ }` mark a repeating group. A composite key lists all its columns.

## 1. The logical model

Names are the exact table and column names of `sql/01_ddl.sql` (in the normalization steps below, spaced words such as "Plot Id" mean `plot_id`). Underlined = primary key. `*` = foreign key. The notes after each line list the alternate (candidate) keys.

- PERSON (<ins>person_id</ins>, full_name, phone, national_id) — national_id is unique, may be NULL
- PLOT (<ins>plot_id</ins>, plot_code, area_m2, registered_on, closed_on) — plot_code is unique
- LAND_EVENT (<ins>event_id</ins>, event_date, event_reason, deed_ref) — deed_ref is unique
- PLOT_LINEAGE (<ins>event_id</ins>\*, <ins>parent_plot_id</ins>\*, <ins>child_plot_id</ins>\*, area_m2_transferred)
- OWNERSHIP (<ins>plot_id</ins>\*, <ins>person_id</ins>\*, <ins>start_date</ins>, end_date, share_pct)
- SEASON (<ins>season_id</ins>, season_name, season_kind, start_date, end_date) — season_name and start_date are each unique
- TENANCY (<ins>plot_id</ins>\*, <ins>season_id</ins>\*, tenant_id\*, rent_egp) — tenant_id points to PERSON
- CROP (<ins>crop_id</ins>, crop_name) — crop_name is unique
- CROP_PLAN (<ins>plot_id</ins>\*, <ins>season_id</ins>\*, crop_id\*)
- ACTUAL_CROP (<ins>plot_id</ins>\*, <ins>season_id</ins>\*, crop_id\*, sown_on, harvested_on, yield_kg)
- INPUT_PRODUCT (<ins>product_id</ins>, product_name, product_kind) — product_name is unique
- INPUT_LOT (<ins>lot_id</ins>, lot_code, product_id\*, supplier_name, received_on) — lot_code is unique
- INPUT_APPLICATION (<ins>plot_id</ins>\*, <ins>lot_id</ins>\*, <ins>applied_on</ins>, quantity_kg)
- CANAL (<ins>canal_id</ins>, canal_name, max_flow_l_s) — canal_name is unique
- IRRIGATION_TURN (<ins>canal_id</ins>\*, <ins>iso_year</ins>, <ins>iso_week</ins>, <ins>turn_day</ins>, plot_id\*, hours_allotted)
- SOIL_SAMPLE (<ins>sample_id</ins>, plot_id\*, sampled_on, ph, salinity_ds_m, organic_matter_pct) — (plot_id, sampled_on) is unique

Foreign keys in words:

| Table | Foreign key | Points to |
|---|---|---|
| PLOT LINEAGE | Event Id | LAND EVENT |
| PLOT LINEAGE | Parent Plot Id, Child Plot Id | PLOT (two different foreign keys to the same table) |
| OWNERSHIP | Plot Id; Person Id | PLOT; PERSON |
| TENANCY | Plot Id; Season Id; Tenant Id | PLOT; SEASON; PERSON |
| CROP PLAN, ACTUAL CROP | Plot Id; Season Id; Crop Id | PLOT; SEASON; CROP |
| INPUT LOT | Product Id | INPUT PRODUCT |
| INPUT APPLICATION | Plot Id; Lot Id | PLOT; INPUT LOT |
| IRRIGATION TURN | Canal Id; Plot Id | CANAL; PLOT |
| SOIL SAMPLE | Plot Id | PLOT |

Why it is in 3NF (the key, the whole key, and nothing but the key): every non-key column is told by the whole primary key and by nothing else. Candidate keys are allowed to tell other columns, so Plot Code, Lot Code and National Id do not break 3NF.

### Functional dependencies of the final tables

`X → Y` means: one value of X goes with exactly one value of Y.

| Table | Functional dependencies (every left side is a candidate key) |
|---|---|
| PERSON | person_id → full_name, phone, national_id; national_id (when known) → person_id |
| PLOT | plot_id → plot_code, area_m2, registered_on, closed_on; plot_code → plot_id |
| LAND_EVENT | event_id → event_date, event_reason, deed_ref; deed_ref (when known) → event_id |
| PLOT_LINEAGE | (event_id, parent_plot_id, child_plot_id) → area_m2_transferred |
| OWNERSHIP | (plot_id, person_id, start_date) → end_date, share_pct |
| SEASON | season_id → season_name, season_kind, start_date, end_date; season_name → season_id; start_date → season_id |
| TENANCY | (plot_id, season_id) → tenant_id, rent_egp |
| CROP | crop_id → crop_name; crop_name → crop_id |
| CROP_PLAN | (plot_id, season_id) → crop_id |
| ACTUAL_CROP | (plot_id, season_id) → crop_id, sown_on, harvested_on, yield_kg |
| INPUT_PRODUCT | product_id → product_name, product_kind; product_name → product_id |
| INPUT_LOT | lot_id → lot_code, product_id, supplier_name, received_on; lot_code → lot_id |
| INPUT_APPLICATION | (plot_id, lot_id, applied_on) → quantity_kg |
| CANAL | canal_id → canal_name, max_flow_l_s; canal_name → canal_id |
| IRRIGATION_TURN | (canal_id, iso_year, iso_week, turn_day) → plot_id, hours_allotted |
| SOIL_SAMPLE | sample_id → plot_id, sampled_on, ph, salinity_ds_m, organic_matter_pct; (plot_id, sampled_on) → sample_id |

## 2. Normalization of raw form 1: the season record sheet

The cooperative's clerk fills one sheet per season listing, for each plot, the tenant, the planned and actual crop and the inputs spread.

### Raw form (unnormalized)

```
SEASON SHEET (Season Name, Start Date, End Date,
              { Plot Code, Plot Area, Owner Names,
                Tenant Id, Tenant Name, Tenant Phone, Rent,
                Planned Crop, Actual Crop, Sown On, Harvested On, Yield, Total Yield Of Sheet,
                { Lot Code, Product Name, Product Kind, Supplier, Received On, Applied On, Quantity } } )
```

Business rules read from the story: one season name = one start and end. One plot code = one area. A plot has one tenant, one planned crop and at most one actual crop per season (assumptions 6 and 10). One tenant id = one name and one phone. One lot code = one product, supplier and received date. One product name = one kind. A lot can be applied to a plot on several dates.

### Functional dependencies of the form (after inventing identifiers)

```
Season Id                        → Season Name, Start Date, End Date
Plot Id                          → Plot Code, Plot Area
(Season Id, Plot Id)             → Tenant Id, Rent, Planned Crop, Actual Crop, Sown On, Harvested On, Yield
Tenant Id                        → Tenant Name, Tenant Phone
Lot Code (= Lot Id)              → Product Name, Supplier, Received On
Product Name                     → Product Kind
(Plot Id, Lot Id, Applied On)    → Quantity
```

### Tidy up (before 1NF)

* **Total Yield Of Sheet** is calculated: remove it (a query sums it).
* **Owner Names** is a hidden repeating group (co-owners) and it is not a fact about the season but about the plot **over time** (it changes when land is sold). Remove it from this sheet; it becomes OWNERSHIP, with a period and a share.
* Invent identifiers: **Plot Id** for plots, **Season Id** for seasons, **Crop Id**, **Lot Id**, **Product Id**, because names can change or repeat (the same reasoning as Challenge 7 in Section 5).
* **Season Id** on the inner group is derivable from the application date and the plot: do not repeat it there.

### 1NF: remove the repeating groups (twice, because they are nested)

```
SEASON         (Season Id, Season Name, Start Date, End Date)
PLOT SEASON    (Season Id*, Plot Id, Plot Code, Plot Area, Tenant Id, Tenant Name, Tenant Phone, Rent,
                Planned Crop, Actual Crop, Sown On, Harvested On, Yield)
APPLICATION    (Plot Id*, Lot Code, Applied On, Quantity, Product Name, Product Kind, Supplier, Received On)
```

Keys: PLOT SEASON = Season Id + Plot Id (one row per plot per season). APPLICATION = Plot Id + Lot Code + Applied On (the same lot can be spread on the same plot on different days; the date is needed).

### 2NF: remove partial dependencies (columns that depend on only part of a composite key)

* In PLOT SEASON (key Season Id + Plot Id): Plot Code and Plot Area depend on **Plot Id only** -> move to PLOT.
* In APPLICATION (key Plot Id + Lot Code + Applied On): Product Name, Product Kind, Supplier and Received On depend on **Lot Code only** -> move to INPUT LOT (with Lot Id as key).

```
PLOT           (Plot Id, Plot Code, Plot Area)
INPUT LOT      (Lot Id, Lot Code, Product Name, Product Kind, Supplier, Received On)
PLOT SEASON    (Season Id*, Plot Id*, Tenant Id, Tenant Name, Tenant Phone, Rent,
                Planned Crop, Actual Crop, Sown On, Harvested On, Yield)
APPLICATION    (Plot Id*, Lot Id*, Applied On, Quantity)
```

### 3NF: remove transitive dependencies (a non-key column that tells another non-key column)

* In PLOT SEASON: Tenant Name and Tenant Phone depend on **Tenant Id**, which is not the key -> move to PERSON.
* In INPUT LOT: Product Kind depends on **Product Name**, a non-key column -> move to INPUT PRODUCT (Product Id, Product Name, Product Kind).

### Design choices (not forced by normalization)

**CROP.** Planned Crop and Actual Crop are only names; no other column depends on them, so 3NF does not ask for a CROP table. We invent an identifier (the tidy-up step) so a crop is spelled once, and store Crop Id*.

**Splitting PLOT SEASON.** PLOT SEASON now contains three groups of columns that all have the same key: the **tenancy** (Tenant Id, Rent), the **plan** (Planned Crop) and the **actual crop** (Sown On, Harvested On, Yield, Actual Crop). They are all in 3NF in one table. We split them anyway (decision D8 in the solution document): tenancy exists only when the plot is rented, a plan exists only when someone planned, an actual crop only when something was sown. In one table the optional groups would be NULL together, and the plan and the actual crop are different facts.

### Result: the final tables from this form

```
SEASON (Season Id, Season Name, Season Kind, Start Date, End Date)
PLOT (Plot Id, Plot Code, Area M2, Registered On, Closed On)
PERSON (Person Id, Full Name, Phone, National Id)
OWNERSHIP (Plot Id*, Person Id*, Start Date, End Date, Share Pct)          <- from "Owner Names"
TENANCY (Plot Id*, Season Id*, Tenant Id*, Rent Egp)
CROP (Crop Id, Crop Name)
CROP PLAN (Plot Id*, Season Id*, Crop Id*)
ACTUAL CROP (Plot Id*, Season Id*, Crop Id*, Sown On, Harvested On, Yield Kg)
INPUT PRODUCT (Product Id, Product Name, Product Kind)
INPUT LOT (Lot Id, Lot Code, Product Id*, Supplier Name, Received On)
INPUT APPLICATION (Plot Id*, Lot Id*, Applied On, Quantity Kg)
```

These are the same tables, with the same keys, as in section 1 and in `sql/01_ddl.sql`.

## 3. Normalization of raw form 2: the canal weekly turn sheet

The canal master fills one sheet per canal per week.

### Raw form (unnormalized)

```
CANAL TURN SHEET (Canal Name, Max Flow, Year, Week,
                  { Turn Day, Plot Code, Plot Area, Owner Name, Hours } )
```

Rules: one canal name = one maximum flow. A canal gives water to **one plot per day**. A plot can appear on the sheets of two canals in the same week, and could even get two days from the same canal. One plot code = one area.

### Functional dependencies of the form (after inventing identifiers)

```
Canal Id                            → Canal Name, Max Flow
Plot Id                             → Plot Code, Plot Area
(Canal Id, Year, Week, Turn Day)    → Plot Id, Hours
```

### Tidy up

* **Owner Name** is a fact about the plot at a date (and there may be several owners). It does not belong on the sheet; remove it. The owner is found in OWNERSHIP.
* Invent **Canal Id** and **Plot Id**.
* Split Year and Week as two columns (the week number alone repeats every year).

### 1NF: remove the repeating group

```
SHEET (Canal Id, Year, Week, Canal Name, Max Flow)
TURN  (Canal Id*, Year*, Week*, Turn Day, Plot Id, Plot Code, Plot Area, Hours)
```

Key of TURN: Canal Id + Year + Week + **Turn Day**. Plot Id + Week is **not** a key candidate: a plot can have two turns in one week. The key is not Canal + Year + Week + Plot because the same canal can give the same plot two days.

### 2NF

* SHEET (key Canal Id + Year + Week): Canal Name and Max Flow depend on **Canal Id only** -> move to CANAL. What remains of SHEET is only its key; a week with no turns carries no fact, so **no SHEET table is needed**. (A canal with no turns in a week simply has no rows; query Q2c returns zero rows, which is the right answer.)
* TURN: Plot Code and Plot Area depend on Plot Id, which is not part of the key, so they are a transitive problem, treated in 3NF.

```
CANAL (Canal Id, Canal Name, Max Flow)
TURN  (Canal Id*, Year*, Week*, Turn Day, Plot Id, Plot Code, Plot Area, Hours)
```

### 3NF

* In TURN: Plot Code and Plot Area depend on **Plot Id**, a non-key column -> they live in PLOT (already created by form 1).

### Result

```
CANAL (Canal Id, Canal Name, Max Flow L S)
IRRIGATION TURN (Canal Id*, Iso Year, Iso Week, Turn Day, Plot Id*, Hours Allotted)
PLOT (Plot Id, ...)   <- shared with form 1
```

## 4. Why we normalized two forms and also wrote the full model

The project requires normalization of **at least two raw forms**. These two cover all the interesting cases: nested repeating groups, hidden repeating groups (co-owners), composite keys (plot + season, canal + week + day), partial dependencies, transitive dependencies, derived data removed, and a design choice that normalization does not decide. The other tables (LAND EVENT, PLOT LINEAGE, SOIL SAMPLE) have no raw form in the story; they were found by the E-R approach (entity classes from the nouns in the story) and then checked against 3NF.
