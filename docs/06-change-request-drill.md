# Surprise change request: how to answer

Project rule 2: at the discussion the instructor adds one new business rule. The team must say **which entity classes, relationships and tables change, before touching the database**.

## The method (say it in this order)

1. Restate the new rule in one sentence and say which of our **assumptions** (solution document, section 2) it breaks.
2. **Entity classes:** which change their definition ("what is one instance"), which are new, which are untouched.
3. **Relationships:** which of the 20 sentences (R1-R20) change must/may or one/many.
4. **Tables:** new tables, changed keys, new columns, constraints and triggers to change. Say what stays the same: that shows the model is stable.
5. **Queries and checks** that need rewriting.
6. **Existing data:** how it is migrated (usually "every old row gets the default value").
7. Only then say "and now I would change the DDL" and show the SQL.

## Worked example 1: "A plot can carry two crops in one season (intercropping)"

* **Breaks:** assumption 10 (one crop per plot per season), decision D9.
* **Entity classes:** CROP PLAN and ACTUAL CROP change their definition: one instance is now "one crop on one plot in one season", distinguished by plot + season + crop. Nothing else changes: PLOT, SEASON, CROP, TENANCY are untouched.
* **Relationships:** R9 and R12 keep their words ("each PLOT may be planned through / may carry one or more ..."), but the *one or more* is now really used. No new relationship.
* **Tables:** `crop_plan` and `actual_crop`: primary key changes from `(plot_id, season_id)` to `(plot_id, season_id, crop_id)`. A new column `area_share_pct` (how much of the plot each crop covers) is needed, with a check that the shares of one plot-season add up to at most 100. The `trg_*_plot_in_season` triggers (insert and update) must be created again on the new tables.
* **Queries:** Q1 (more rows per season), Q5 (yield per m2 must use the covered area, not the whole plot), Q6 (plan vs actual is now per crop), Q11 and check C9 (compare per crop); check C8 (sown inside its season) is unchanged.
* **Data:** every existing row gets `area_share_pct = 100`.
* **Why it is not worse:** the plan and the actual crop were already separate tables, and the key is the only thing that moves.

```sql
-- sketch, not executed
ALTER TABLE actual_crop RENAME TO actual_crop_old;
CREATE TABLE actual_crop (
  plot_id INTEGER NOT NULL, season_id INTEGER NOT NULL, crop_id INTEGER NOT NULL,
  area_share_pct INTEGER NOT NULL DEFAULT 100 CHECK (area_share_pct BETWEEN 1 AND 100),
  sown_on TEXT NOT NULL, harvested_on TEXT, yield_kg INTEGER,
  PRIMARY KEY (plot_id, season_id, crop_id));
INSERT INTO actual_crop SELECT plot_id, season_id, crop_id, 100, sown_on, harvested_on, yield_kg FROM actual_crop_old;
```

## Worked example 2: "A plot can be shared between several tenants in the same season (part of the plot each)"

* **Breaks:** assumption 6 (whole plot, one tenant), decision D7.
* **Entity classes:** TENANCY now means "one tenant's rental of **part** of one plot in one season"; distinguished by plot + season + tenant.
* **Relationships:** R3 stays; R5 stays; the *one tenant per plot per season* is no longer a rule.
* **Tables:** `tenancy` primary key becomes `(plot_id, season_id, tenant_id)`; new column `area_m2_rented`; the sum of rented areas of a plot in a season must not exceed `plot.area_m2` (a trigger or a check query, like C1). The crop tables are not affected unless the crop also differs per tenant (then example 1 applies too).
* **Queries:** Q3 still works (count distinct plots per farmer and owner) but the question "two plots" now ignores area; Q12 (rent income) is unchanged because rent is per tenancy row.
* **Data:** every existing row gets `area_m2_rented = area_m2` of its plot.

## Worked example 3: "Rent can start and end on any date, not only per season"

* **Breaks:** assumption 7, decision D7 (the rejected alternative becomes the answer).
* **Entity classes:** TENANCY changes: one instance is "one tenant's rental of one plot for a period"; distinguished by plot + start date. SEASON is no longer part of its key; SEASON is only related to crops now.
* **Relationships:** R4 (SEASON - TENANCY) **disappears**.
* **Tables:** `tenancy` loses `season_id`, gains `start_date`, `end_date`; same overlap trigger as `ownership` (copy `trg_ownership_no_overlap` and `..._upd`). The `trg_tenancy_plot_in_season` triggers are removed, and check C12 changes.
* **Queries:** Q3 must define "in the same season" as "the two rentals overlap the same season dates", Q12 splits rent over seasons, check C9 is unaffected.

## Worked example 4: "A canal can give water to two plots at the same time on one day (shared turn)"

* **Breaks:** assumption 13.
* **Entity classes:** IRRIGATION TURN: one instance is now "one plot's share of one canal day", distinguished by canal + year + week + day + plot.
* **Relationships:** R18, R19 unchanged in words.
* **Tables:** `irrigation_turn` primary key adds `plot_id`; `hours_allotted` stays; a check that all hours of one canal day add up to at most 24. Nothing else changes.
* **Queries:** Q2 (unchanged), Q10 (unchanged).

## Worked example 5: "Co-owners have shares" (and shares are fractions)

* **First say:** co-ownership with percentage shares is **already** in the model (assumption 5, `ownership.share_pct`, plot A1b2). Nothing to change for that.
* **The likely follow-up:** inheritance shares such as 1/3 or 1/6. `share_pct` is a whole number, so three equal heirs cannot be stored exactly. This is a real limit.
* **Entity classes and relationships:** unchanged.
* **Tables:** replace `share_pct` with `share_parts` out of a fixed total (for example 24ths, or numerator and denominator); the two share triggers and check C6 compare with the total instead of 100.
* **Queries:** Q12 divides by the total. **Data:** convert each percentage.

## Worked example 6: "A tenant may sub-let the plot to another farmer"

* **Breaks:** assumption 6 (one tenant per plot per season) in the sense of who actually farms it.
* **Entity classes:** new SUBLEASE: one instance is "a tenant passing one rented plot to another person for one season". TENANCY is unchanged.
* **Relationships:** Each TENANCY may be sub-let through one SUBLEASE; each SUBLEASE must be of one and only one TENANCY. Each PERSON may be the sub-tenant in one or more SUBLEASEs.
* **Tables:** `sublease (plot_id*, season_id*, subtenant_id*, rent_egp)`, primary key `(plot_id, season_id)`, composite foreign key to `tenancy`; a trigger so the sub-tenant is not the tenant. Sub-letting part of a plot would add `area_m2`.
* **Queries:** decide with the client whom Q3 counts as "renting from the owner" (we would say the tenant).
* **Data:** no existing row changes.

## Questions the instructor may also ask about the model (short answers)

* *Why can a plot not just be edited?* Because Query 1 needs the old plots (decision D1).
* *Why is the lineage a table and not a column?* A merge has two parents (D2).
* *Why no `event_type`?* Derivable (D4, section 7 of the solution document).
* *What if a plot is split in the middle of a season?* Assumption 9, view `v_plot_season`.
* *Where is "who was the owner of this land in 2024" if the plot has since been merged?* Follow the lineage to the old plot and read `ownership` there.
* *Is `season_kind` a transitive dependency? Why inclusive and exclusive end dates? Why a harvest after the plot was closed?* See section 7 of the solution document.
