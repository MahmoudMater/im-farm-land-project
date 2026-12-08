# Team roles (6 members)

Four domain roles plus two shared roles. Names are left blank for the team to fill in. Part of the grade (5 of 15) is individual, so every role includes an "explain alone" duty: each person must be able to defend their own part and still explain the whole model.

| # | Role | Owner |
|---|---|---|
| 1 | Land & Lineage | _name_ |
| 2 | People & Tenancy | _name_ |
| 3 | Crops & Inputs | _name_ |
| 4 | Water & Soil | _name_ |
| 5 | Queries & Data | _name_ |
| 6 | Docs & Integration | _name_ |

## 1. Land & Lineage
- **Entities:** plots, plot lineage (splits and merges with area shares), plot status/dates.
- **Owns:** the lineage design decision (never edit old plots, link new ones), area-share rule, the recursive part of required Query 1.
- **Deliverables:** entity definitions and relationship sentences for its entities; DDL for them; one normalization example.
- **Discussion prep:** be ready for a change request such as "a plot can be split in three parts, or merged from plots with different owners".

## 2. People & Tenancy
- **Entities:** owners, farmers/tenants (and people who are both), ownership periods, rental/tenancy periods per season.
- **Owns:** period rules (no overlapping tenancy of one plot), required Query 3 (farmers who rented two plots from the same owner in the same season).
- **Deliverables:** definitions, relationship sentences, DDL, constraint for overlaps.
- **Discussion prep:** change request such as "co-owners with percentage shares" or "sub-letting".

## 3. Crops & Inputs
- **Entities:** seasons, crops, crop plans, actual crops, yields, fertilizer lots, inputs applied.
- **Owns:** plan vs actual decision, how crop history attaches to plots (feeds Query 1), traceability of fertilizer lots.
- **Deliverables:** definitions, relationship sentences, DDL, one normalization example (for instance a crop-plan form with repeating crops per plot).
- **Discussion prep:** change request such as "two crops on one plot in one season".

## 4. Water & Soil
- **Entities:** canals, irrigation turns (schedule per week), soil samples.
- **Owns:** the many-to-many between plots and canals through turns, required Query 2 (plots irrigated from canal C in week W), soil sample link to plots that later split.
- **Deliverables:** definitions, relationship sentences, DDL, composite-key reasoning (Section 4 style).
- **Discussion prep:** change request such as "a plot draws from two canals" or "turns change mid-week".

## 5. Queries & Data
- **Owns:** sample data (15+ rows in main tables, including awkward cases), load scripts, 8+ queries (the 3 required plus 5 more), saved outputs.
- **Deliverables:** `sql/02_load_data.sql`, `sql/04_queries.sql`, `outputs/` results, check that every query is correct on the data.
- **Works with everyone:** needs each domain owner's tables early; proposes extra queries (for example yield per crop per plot lineage, soil tests before and after a split).
- **Discussion prep:** explain any query alone and say what data would break it.

## 6. Docs & Integration
- **Owns:** the 10+ client questions and assumptions, the solution document, conceptual E-R diagram integration, consistency of names across roles, the problems-faced log (5+), citations, repo hygiene.
- **Deliverables:** `docs/` files, final merged DDL runs end to end.
- **Discussion prep:** lead the mock change-request drill: pick a new rule, list changed entities, relationships and tables before touching the database.

## Shared duties
- Everyone writes at least one problems-log entry from their own area.
- Everyone reviews the E-R diagram before it is frozen.
- Everyone cites anything taken from a tool, book or classmate, and can explain it.

## Study files

Each role has a study file in `docs/roles/` (Egyptian Arabic) that explains the part that role is responsible for, with the reasoning, the queries, likely discussion questions with answers, and a worked change request.
