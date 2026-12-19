# Solution document: The Plot That Split

Deliverable 1 of the project. Table and column names here are exactly the names in `sql/01_ddl.sql`. All people, plots, amounts and dates are fictional.

## 1. The business problem in our own words

A farming cooperative looks after thousands of land plots. The land does not stay still: a plot is divided between heirs, or a buyer joins two plots into one. Each season a plot may be rented to a different farmer, planted with a different crop, watered from a shared canal on a turn schedule, and tested for soil quality.

When the cooperative advises a farmer about a plot **today**, it needs everything that ever happened on **that exact piece of land**, even before the boundaries changed. A plot that exists today may be made from pieces of three older plots. So the database must be able to answer "what grew on the land that is now plot P, before it was split?" without losing anything when plots change.

Our design principle: **a plot is never edited when its boundary changes. The old plot is closed, new plots are registered, and a lineage table records which area went where.**

## 2. Questions we would ask the client, and our assumptions

(The project rule asks for at least 10 questions. There was no real client, so every answer below is an **assumption** the team made. We would confirm them in a real interview.)

| # | Question to the client | Assumption we made |
|---|---|---|
| 1 | Does every plot have its own registry number? Can two plots share a code? | Each plot has an internal id and a unique code (A1, A1b, ...). |
| 2 | When a plot is split or merged, does the old plot keep its identity? | No. The old plot is closed on the event date; new plots are registered on that date. |
| 3 | Does the area always add up in a split or a merge (roads, canals, measuring errors)? | Yes. Area is never lost: every parent plot is fully used and every child plot is fully explained (checks C1, C2). |
| 4 | Can part of plot A and part of plot B go into new plots in the same event? | Yes: many parents and many children per event. Sample event 8 re-divides G1 and G2 into M1 and M2. |
| 5 | Can a plot have several owners at once? | Yes (co-ownership). Each owner has a percentage share; the shares add up to 100. |
| 6 | Does a tenant rent a whole plot or part of it? | A whole plot. One tenant per plot per season. |
| 7 | Is the rental unit the season? Can a tenant leave in the middle of a season? | The unit is the season. Mid-season changes of tenant are not modeled. |
| 8 | What is a season? Fixed dates? Can seasons overlap? | Two per year (winter 1 Nov to 30 Apr, summer 1 May to 31 Oct), no overlaps. |
| 9 | If a plot is split or merged in the middle of a season, which plot owns that season's crop? | The old plot keeps the crop record of the season in progress; the new plots start with the **next** season. Formally: a plot belongs to a season if it was registered on or before the season start and not closed on or before the season start (view `v_plot_season`). |
| 10 | Can two crops grow on one plot in one season (intercropping)? | No, one crop per plot per season. (This is the likely "surprise change request"; see section 9.) |
| 11 | Is a crop plan always made? What if the farmer plants something else, or nothing? | The plan and the actual crop are separate facts. They can differ, and the actual crop can be missing (fallow). |
| 12 | Do you need to trace fertilizer lots (recall) and which plots got them? | Yes. Product, lot and application are three levels. The supplier is kept as text on the lot. |
| 13 | Does a canal serve several plots at the same time? Can a plot use two canals? | A canal serves one plot per day in a week (its "turn"). A plot may use two canals in the same week. Turns are the schedule, not measured water use. |
| 14 | Is a soil sample about the whole plot or part of it? What happens to old samples when the plot is split? | The whole plot as it was. Old samples stay with the old plot; the history of a current plot reaches them through the lineage. |
| 15 | Is an "owner" a different kind of person from a "farmer"? | No. One `person` table; owner and tenant are roles played through `ownership` and `tenancy`. |
| 16 | Do you need the history of rent prices or only the rent of each tenancy? | Only the rent of each tenancy. |
| 17 | For "who owned this plot in season X" when ownership changes mid-season? | We use the owner on the **first day** of the season. |
| 18 | When a plot has co-owners, does "rented from the same owner" count each co-owner? | Yes: the plot counts once for each of its owners. |

## 3. Entity classes

For each class: what is **one instance**, and what **distinguishes** one instance from another.

| Entity class | One instance is... | Distinguished by |
|---|---|---|
| PERSON | one human being known to the cooperative, whatever role they play | `person_id` (national id is a candidate key when known) |
| PLOT | one piece of land with one boundary and one area, during the time that boundary does not change. A split or merge ends it and creates new plots. | `plot_id`; the human-readable `plot_code` is also unique |
| LAND EVENT | one occasion on which land was re-divided (inheritance, sale and merge) | `event_id`; the deed reference when there is one |
| PLOT LINEAGE | one fact "this many m2 of the parent plot became part of the child plot in this event" | event + parent plot + child plot |
| OWNERSHIP | one period during which one person owned one plot with one share | plot + person + start date |
| SEASON | one growing season (winter or summer of a given year) | `season_id`; the name is unique ("Summer 2026") |
| TENANCY | the renting of one plot to one tenant for one season | plot + season |
| CROP | one kind of crop (wheat, rice, ...) | `crop_id`; name is unique |
| CROP PLAN | what was intended to grow on one plot in one season | plot + season |
| ACTUAL CROP | what really was sown, and the harvest, on one plot in one season | plot + season |
| INPUT PRODUCT | one kind of fertilizer, compost or pesticide | `product_id`; name is unique |
| INPUT LOT | one delivery batch of a product from a supplier | `lot_id`; lot code is unique |
| INPUT APPLICATION | one spreading of one lot on one plot on one date | plot + lot + date |
| CANAL | one irrigation canal | `canal_id`; name is unique |
| IRRIGATION TURN | one day of water from one canal to one plot in one week | canal + ISO year + ISO week + day of week |
| SOIL SAMPLE | one soil test of one plot on one date | `sample_id`; also unique per plot and date |

## 4. Relationships: two sentences each (must / may, one / one or more)

### 4.1 Conceptual level: the many-to-many relationships of the story

| # | Sentence 1 | Sentence 2 | Resolved by |
|---|---|---|---|
| M1 | Each PERSON may own one or more PLOTs. | Each PLOT must be owned by one or more PERSONs. | OWNERSHIP |
| M2 | Each PERSON may rent one or more PLOTs (in a SEASON). | Each PLOT may be rented by one or more PERSONs over the seasons. | TENANCY |
| M3 | Each CROP may be planned for one or more PLOTs. | Each PLOT may be planned for one or more CROPs over the seasons. | CROP PLAN |
| M4 | Each CROP may be grown on one or more PLOTs. | Each PLOT may grow one or more CROPs over the seasons. | ACTUAL CROP |
| M5 | Each INPUT LOT may be spread on one or more PLOTs. | Each PLOT may receive one or more INPUT LOTs. | INPUT APPLICATION |
| M6 | Each CANAL may water one or more PLOTs. | Each PLOT may be watered by one or more CANALs. | IRRIGATION TURN |
| M7 | Each PLOT may be made from one or more older PLOTs. | Each PLOT may become part of one or more newer PLOTs. | PLOT LINEAGE (with LAND EVENT) |

### 4.2 After resolving them: one-to-many only

| # | Relationship | Sentence 1 | Sentence 2 |
|---|---|---|---|
| R1 | PLOT - OWNERSHIP | Each PLOT must be owned through one or more OWNERSHIPs. | Each OWNERSHIP must be of one and only one PLOT. |
| R2 | PERSON - OWNERSHIP | Each PERSON may hold one or more OWNERSHIPs. | Each OWNERSHIP must be held by one and only one PERSON. |
| R3 | PLOT - TENANCY | Each PLOT may be rented through one or more TENANCYs. | Each TENANCY must be for one and only one PLOT. |
| R4 | SEASON - TENANCY | Each SEASON may contain one or more TENANCYs. | Each TENANCY must be in one and only one SEASON. |
| R5 | PERSON - TENANCY | Each PERSON may be the tenant in one or more TENANCYs. | Each TENANCY must be taken by one and only one PERSON. |
| R6 | LAND EVENT - PLOT LINEAGE | Each LAND EVENT must consist of one or more PLOT LINEAGEs. | Each PLOT LINEAGE must belong to one and only one LAND EVENT. |
| R7 | PLOT (parent) - PLOT LINEAGE | Each PLOT may be the parent in one or more PLOT LINEAGEs. | Each PLOT LINEAGE must have one and only one PLOT as its parent. |
| R8 | PLOT (child) - PLOT LINEAGE | Each PLOT may be the child in one or more PLOT LINEAGEs. | Each PLOT LINEAGE must have one and only one PLOT as its child. |
| R9 | PLOT - CROP PLAN | Each PLOT may be planned through one or more CROP PLANs. | Each CROP PLAN must be for one and only one PLOT. |
| R10 | SEASON - CROP PLAN | Each SEASON may schedule one or more CROP PLANs. | Each CROP PLAN must be for one and only one SEASON. |
| R11 | CROP - CROP PLAN | Each CROP may be planned in one or more CROP PLANs. | Each CROP PLAN must be for one and only one CROP. |
| R12 | PLOT - ACTUAL CROP | Each PLOT may carry one or more ACTUAL CROPs. | Each ACTUAL CROP must be on one and only one PLOT. |
| R13 | SEASON - ACTUAL CROP | Each SEASON may record one or more ACTUAL CROPs. | Each ACTUAL CROP must be in one and only one SEASON. |
| R14 | CROP - ACTUAL CROP | Each CROP may be grown in one or more ACTUAL CROPs. | Each ACTUAL CROP must be of one and only one CROP. |
| R15 | INPUT PRODUCT - INPUT LOT | Each INPUT PRODUCT may be delivered in one or more INPUT LOTs. | Each INPUT LOT must be of one and only one INPUT PRODUCT. |
| R16 | INPUT LOT - INPUT APPLICATION | Each INPUT LOT may be spread in one or more INPUT APPLICATIONs. | Each INPUT APPLICATION must use one and only one INPUT LOT. |
| R17 | PLOT - INPUT APPLICATION | Each PLOT may receive one or more INPUT APPLICATIONs. | Each INPUT APPLICATION must be on one and only one PLOT. |
| R18 | CANAL - IRRIGATION TURN | Each CANAL may have one or more IRRIGATION TURNs. | Each IRRIGATION TURN must be on one and only one CANAL. |
| R19 | PLOT - IRRIGATION TURN | Each PLOT may receive one or more IRRIGATION TURNs. | Each IRRIGATION TURN must be for one and only one PLOT. |
| R20 | PLOT - SOIL SAMPLE | Each PLOT may have one or more SOIL SAMPLEs. | Each SOIL SAMPLE must be taken from one and only one PLOT. |

Two "must" sentences the database **cannot** enforce with keys alone (R1 and R6, the "one or more" side). They are enforced by the checks in `sql/03_checks.sql` (C5, C7): every plot has an owner from its first day, and the lineage rows of an event add up.

## 5. Design decisions and the alternatives we rejected

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| D1 | Close the old plot and register new plots when land changes. | Keep one plot row and edit its area and boundary. | Editing destroys the history. Query 1 ("land that is now plot P, before it was split") would be impossible. |
| D2 | `plot_lineage` as its own table (event, parent, child, area). | A column `parent_plot_id` inside `plot`. | A merge has **two** parents; a single column cannot hold them (a repeating group). Also each link needs its own area. |
| D3 | Store the transferred **area** in m2. | Store a percentage share. | Percentages can be calculated from areas but areas cannot be calculated from percentages; areas let us check that nothing is lost (C1, C2). |
| D4 | Do not store "split" or "merge" on the event. | A column `event_type`. | It is derivable: one parent and many children = split; many parents and one child = merge. Storing it creates a second copy that can disagree. |
| D5 | One `person` table; roles through `ownership` and `tenancy`. | Separate OWNER and FARMER tables. | One person can be both (Samir owns B12 and rents A2). Two tables would copy the person. |
| D6 | `ownership` with a start and an end date and a share. | A column `current_owner_id` in `plot`. | Loses ownership history and co-ownership. |
| D7 | `tenancy` keyed by plot + season. | Tenancy with free start and end dates. | The story says "rented per season". Dates would need an overlap rule and give no benefit here. |
| D8 | `crop_plan` and `actual_crop` as two tables. | One table with a planned crop and nullable actual columns. | Plan and actual are different facts; the actual columns are all NULL together when nothing was planted. A change of plan does not change the actual. |
| D9 | Key of plan and actual crop is plot + season (one crop). | Key including the crop (several crops per plot per season). | Matches assumption 10. It also makes the change request in section 9 a real exercise. |
| D10 | Store ISO year and ISO week as two integer columns. | Store `week_start` date; or a WEEK table. | SQLite has no portable ISO-week function. Two integers can be compared directly and make Query 2 a plain equality. |
| D11 | Product, lot and application are three tables. | Put the product name on the application. | The lot is what a recall needs. Product name and kind depend on the product, not on the application (3NF). |
| D12 | `v_plot_season` view for "which plots exist in a season". | A stored table plot x season. | The rule is derivable from plot dates; a stored table would need maintenance. |
| D13 | The season of an input application is not stored. | A `season_id` column on `input_application`. | It is derivable from the date. |
| D14 | SQLite, run with Python's standard library. | PostgreSQL (originally proposed). | Neither PostgreSQL nor a diagram renderer is installed on our machine and the team would need to install a server. SQLite runs anywhere. The cost: no exclusion constraints, so overlaps are enforced by triggers (problem 4 in the problems log). The SQL is standard apart from the triggers and date functions. |
| D15 | Two views for history: `v_plot_ancestry` (every older plot whose land is in a plot) and `v_land_history` (owners, tenants, crops, inputs, water and soil of that land). | Write a recursive query again for every kind of history. | The story asks for the **full** history of a piece of land, not only its crops (Query 13). |

## 6. Where the rules are enforced

| Business rule | Enforced by |
|---|---|
| A plot code is unique | `UNIQUE` on `plot.plot_code` |
| Every foreign key value exists | `PRAGMA foreign_keys = ON` and `REFERENCES` |
| One tenant per plot per season | primary key `(plot_id, season_id)` |
| A canal serves one plot per day | primary key `(canal_id, iso_year, iso_week, turn_day)` |
| The same person does not own a plot twice at once | triggers `trg_ownership_no_overlap` and `..._upd` (insert and update) |
| Co-owner shares do not exceed 100% | triggers `trg_ownership_share_limit` and `..._upd` |
| Tenancy and crops are for plots that exist in that season | triggers `trg_*_plot_in_season` (insert and update); check C12 catches rows left behind if a plot's dates are changed later |
| ISO week 53 only in years that have it | `CHECK` on `irrigation_turn` |
| Dates are real dates in ISO format | `CHECK (col GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND col = COALESCE(date(julianday(col)), ''))` on all 14 date columns (problem 16) |
| Areas add up in a split or merge | checks C1, C2 (cannot be a row constraint) |
| Shares add up to exactly 100 | check C6 |

Limits: the triggers watch the table being written, not `plot` or `season`; changing dates there is only caught afterwards by the checks.

## 7. Derivable columns: removed, or kept on purpose

| Derivable fact | Decision |
|---|---|
| Event type (split or merge) | Removed. Derived by counting. |
| Season of an input application | Removed. Derived from the date. |
| Owner name on a canal sheet or a crop sheet | Removed. It is a fact of the plot at a date, read from `ownership`. |
| Total yield of a plot | Not stored. A query sums it. |
| Total rent | Not stored. |
| Area of a child plot = sum of inbound transferred areas | **Kept on purpose** in `plot.area_m2` (you need the area for plots that have no lineage). Check C2 catches any disagreement. |
| `plot.registered_on` of a child = event date, `plot.closed_on` of a parent = event date | **Kept on purpose** (lets a plot's life be read from one row). Check C3 catches any disagreement. |
| `season.season_kind` (under assumption 8 it follows from the start date) | **Kept on purpose** as declared data: the calendar rule could change. |

### Points that look odd, and why

* **Is `season_kind` a transitive dependency?** Seasons do not overlap, so `start_date` is itself a candidate key. A dependency on a candidate key does not break 3NF.
* **Child `area_m2` and `registered_on` are derivable: is it still 3NF?** 3NF looks at dependencies inside one table. This redundancy is between tables, kept on purpose and guarded by C2 and C3.
* **Why is `plot.closed_on` exclusive but `ownership.end_date` inclusive?** `closed_on` is the event date, the same day the new plots start, so the old plot does not exist that day. `end_date` is the last day of ownership. It is a convention we chose and document; one convention for both would also work.
* **Why were A1a and C1 harvested (31 March 2026) after they were closed (15 March 2026)?** Assumption 9: the season in progress stays on the old plot, including its harvest. That is why check C11 does not test crop dates.

## 8. Citations and tool use

See `docs/05-citations-and-ai-use.md`. In short: this repo was drafted with an AI assistant; the team must understand and be able to explain every part.

## 9. The change-request drill

The instructor will add one rule at the discussion. Likely ones, with the answer to give **before touching the database**, are in `docs/06-change-request-drill.md`.
