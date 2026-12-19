# Information Modeling Project: Idea 7 — The Plot That Split

Farm Land and Crop History. This file is our working brief. Requirement text is quoted from `Information-Modelling-Project.docx`; everything marked **[Proposal]** is our own suggestion, not a requirement.

## 1. What the course requires

> "Model the business with the E-R approach, turn it into normalized relational tables, build it in a database with test data, and write queries that prove it works."

> "Every team member must be able to explain the whole model. Questions are asked to the team and to individual members at the discussion."

The docx names no DBMS, no drawing tool, no deadline and no team size. Those are open questions to confirm with the instructor.

### Deliverables

| # | Deliverable | Must contain |
|---|---|---|
| 1 | Solution document | The business problem in our own words; assumptions and the questions we asked the client; a definition of every entity class (what makes something an instance, and what makes one instance different from another); every relationship written as two sentences (must/may, one/one or more); design decisions with the alternatives we rejected and why. |
| 2 | Database design | Conceptual E-R diagram; logical model in relational notation, in 3NF, with primary keys and foreign keys marked; normalization steps for at least two raw forms (unnormalized to 3NF); a runnable SQL script (DDL) with keys and constraints. |
| 3 | Problems faced | A log with at least 5 real problems. For each: what went wrong, why, how we fixed it, and what we learned. An unsolved problem is welcome if we explain why. |
| 4 | Data and queries | Sample data (at least 15 rows in the main tables, including awkward cases) and at least 8 SQL queries with results, including the queries listed under our idea. |

### Grading (15 marks)

| Item | Mark | Meaning |
|---|---|---|
| Correct Functionality | 3 | Model and database answer the required queries correctly on our test data. |
| Code Quality | 2 | Clean SQL script, clear names, correct keys and constraints, tables in 3NF. |
| Features & Completeness | 2 | All parts of the story modeled, difficult cases handled, extras added. |
| Input/Output & Logging | 1 | Scripts that load the sample data and saved outputs of the queries. |
| Report & Documentation | 2 | Solution document, E-R diagram, problems-faced log. |
| Individual Work (Discussion) | 5 | Each member answers alone and explains their own part. Can differ between members. |

### Rules

1. **Client interview.** Before modeling, write at least 10 questions we would ask the client, and say what we assumed where the answer is unknown.
2. **Surprise change request.** At the discussion the instructor adds one new business rule. We must say which entity classes, relationships and tables change, before touching the database.
3. **Everything must be explained.** Any text, diagram or SQL from a tool, a book or a classmate must be understood and cited.

## 2. Idea 7: the story

A farming cooperative manages thousands of land plots. Plots are divided between heirs, merged by buyers, rented per season to different farmers, planted with a different crop each season, irrigated from shared canals on a turn schedule, and tested for soil quality. To advise a farmer, the cooperative needs the full history of the exact piece of land, even after its boundaries changed.

### What the team must model (from the docx)

- Plots and plot lineage (splits and merges with area shares), owners and tenants with periods.
- Seasons, crop plans and actual crops, yields, fertilizer lots and inputs.
- Canals, irrigation turns, soil samples.

### Queries the database must answer (from the docx)

1. The crop history of the land that is now plot P, before it was split.
2. Plots irrigated from canal C in week W.
3. Farmers who rented two plots from the same owner in the same season.

We still need at least 5 more queries to reach the 8 required.

## 3. Hard parts to design on purpose

- **Lineage.** A split turns one plot into several; a merge turns several into one. **[Proposal]** never edit the old plot: close it with an end date and create new plots linked through a lineage table (parent, child, area share, date). Query 1 then walks that table backwards (recursive query) and reaches crops grown on ancestors.
- **Area shares.** Decide whether a share is stored as area or as a fraction, and whether children's shares must add up to the parent's area.
- **Time periods.** Ownership and tenancy have start and end dates. A plot should not have two owners (or two tenants) at once unless co-ownership is a deliberate rule.
- **Plan vs actual.** A crop plan (what was intended) and an actual crop (what grew, with yield) are different facts.
- **Shared canals.** Plots and canals are many-to-many through irrigation turns, which carry the week and schedule.
- **Awkward sample data.** Include a plot split and later merged, an owner who is also a tenant, a plot with no crop in a season, a canal with no turns, a soil sample before a split.

## 4. Tech stack

The docx fixes only: **E-R approach, relational notation in 3NF, SQL (DDL + queries)**.

What we chose (decision D14 in `docs/01-solution-document.md`):
- DBMS: **SQLite**, run through Python 3's standard library. PostgreSQL was our first idea, but it is not installed here and SQLite needs nothing. The cost is that overlap rules need triggers (problem 4 in the problems log).
- E-R diagrams: **Mermaid** `erDiagram` (GitHub draws it; the end symbols match the course notation).
- Table notation: `TABLE (PK, column, FK*)` as taught in Section 4.
- One command rebuilds and tests everything: `python3 scripts/run_all.py`.

## 5. Repo layout

```
PROJECT.md   this brief
ROLES.md     the six members and the part each one presents
docs/        01 solution document, 02 E-R diagrams, 03 relational model + normalization,
             04 problems log, 05 citations, 06 change-request drill, roles/ (6 study files, Egyptian Arabic)
sql/         01_ddl.sql, 02_load_data.sql, 03_checks.sql, 04_queries.sql
scripts/     gen_load_data.py (writes 02_load_data.sql), run_all.py (build, check, query, test)
outputs/     saved results: query_results, checks, expected_vs_actual, constraint_tests, self-tests, run_log
```

## 6. Status and milestones

No deadline is given in the docx; confirm the real date and back-plan from it.

1. Client questions and assumptions (10+).
2. Entity list, definitions, relationship sentences.
3. Conceptual E-R diagram v1, reviewed by all six.
4. Two raw forms normalized to 3NF; logical model.
5. DDL script runs clean.
6. Sample data (15+ rows per main table) loads.
7. 8+ queries with saved outputs.
8. Problems log (5+), solution document, final review.
9. Discussion rehearsal, including a mock change request.

## 7. Checklist

- [x] 10+ client questions with assumptions
- [x] Entity definitions (instance, what distinguishes instances)
- [x] Every relationship as two sentences
- [x] Design decisions with rejected alternatives
- [x] Conceptual E-R diagram
- [x] Logical model in 3NF, PK/FK marked
- [x] Normalization of 2+ raw forms
- [x] Runnable DDL with keys and constraints
- [x] Sample data, 15+ rows in main tables, awkward cases
- [x] 8+ queries including the 3 required, with results
- [x] Load scripts and saved outputs
- [x] Problems log, 5+ entries (17 entries, split between members in ROLES.md)
- [x] Citations for anything from tools, books or classmates
- [x] Everyone can explain the whole model (one study guide per member in docs/study-guides/)
- [x] Mock change-request drill prepared (docs/06-change-request-drill.md, one example per member)
