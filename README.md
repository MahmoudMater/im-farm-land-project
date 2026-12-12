# The Plot That Split — Idea 7

Information Modelling team project: an E-R model, a 3NF relational design, a runnable SQLite database with sample data and the queries that prove it works, plus the system design bonus. All data is fictional.

## Run everything

```bash
python3 scripts/run_all.py      # Python 3 only, nothing to install
```

It rebuilds `build/farm.db` from `sql/01_ddl.sql` and `sql/02_load_data.sql`, runs the 12 data-quality checks, runs the 14 queries in 19 blocks (Q1a to Q1d, Q2a to Q2c, Q3 to Q14) and compares every result with the expected answer stored in the script, runs 29 constraint tests (bad inserts and updates that must be rejected, plus legal ones that must be accepted), and writes all of it to `outputs/`. Expected final line: `ALL GOOD`.

If you run the SQL by hand in a GUI tool, set `PRAGMA foreign_keys = ON` on the connection first. SQLite has foreign keys off by default, per connection, so without it a row can point at a plot that does not exist and the key tests pass for the wrong reason.

## The four deliverables and the bonus

| # | What the brief asks for | Where it is |
|---|---|---|
| 1 | Solution document: the business problem, assumptions and client questions, entity classes, every relationship as two sentences, design decisions with the alternatives rejected | [docs/01-solution-document.md](docs/01-solution-document.md) |
| 2 | Database design: conceptual E-R diagram, logical model in 3NF with keys marked, normalization of two raw forms, runnable DDL | [E-R diagrams](docs/02-er-diagrams.md), [relational model and normalization](docs/03-relational-model-and-normalization.md), [sql/01_ddl.sql](sql/01_ddl.sql) |
| 3 | Problems faced: what went wrong, why, how we fixed it and what we learned | [docs/04-problems-log.md](docs/04-problems-log.md) |
| 4 | Data and queries: sample data with the awkward cases, and the queries with their results | [sql/02_load_data.sql](sql/02_load_data.sql), [sql/04_queries.sql](sql/04_queries.sql), [outputs/](outputs/) |
| Bonus | System design, at most 8 pages including diagrams, with the editable source of every figure | [docs/system-design/Idea7_System_Design.pdf](docs/system-design/Idea7_System_Design.pdf), [.docx](docs/system-design/Idea7_System_Design.docx), [diagrams/](docs/system-design/diagrams/) |

Also here: [PROJECT.md](PROJECT.md) (the brief and our checklist), [ROLES.md](ROLES.md), [citations and AI use](docs/05-citations-and-ai-use.md), [change-request drill](docs/06-change-request-drill.md) (the rehearsal for the surprise change request), and [docs/roles/](docs/roles/) (one study file per role, in Egyptian Arabic).

## E-R diagrams

![Logical E-R diagram](docs/images/er-logical.png)

Conceptual version: [er-conceptual.png](docs/images/er-conceptual.png). Resolved version: [er-resolved.png](docs/images/er-resolved.png). Lineage of the sample plots: [lineage.png](docs/images/lineage.png). Mermaid source of all four and the explanation: [docs/02-er-diagrams.md](docs/02-er-diagrams.md).

## The shape of the database

16 tables, 3 views, 10 triggers, 12 data-quality checks. The sample data has 20 people, 27 plots and eight land events: a plot split between two heirs, two plots merged by one buyer, a plot split and later rejoined, a plot split and merged with another in the same event, a three-way split, a merge in the middle of a season, co-ownership at 60 and 40 per cent, and a plot rented by someone who also owns land.

## One change from the original DDL

The date guard on every date column used to be `CHECK (col = date(col))`. On SQLite 3.37.2 `date('2026-02-30')` returns the string unchanged, so 30 February, 31 April and 29 February in a common year were accepted, while month 13 was rejected. The runner reported exactly this as its only failure.

It is now a format test plus a round trip through `julianday`, on 12 date columns. With it the runner prints `ALL GOOD`, all 29 constraint tests pass, the sample data loads unchanged, and all 19 query results are identical to before. `outputs/` was regenerated from the patched DDL, so the saved evidence matches the code in this repository.

## Study files, one per role (Egyptian Arabic)

1. [Land & Lineage](docs/roles/role-1-land-and-lineage.md)
2. [People & Tenancy](docs/roles/role-2-people-and-tenancy.md)
3. [Crops & Inputs](docs/roles/role-3-crops-and-inputs.md)
4. [Water & Soil](docs/roles/role-4-water-and-soil.md)
5. [Queries & Data](docs/roles/role-5-queries-and-data.md)
6. [Docs & Integration](docs/roles/role-6-docs-and-integration.md)

## Note

The first draft of this repository was produced with an AI assistant. Every team member must read, understand and be able to explain all of it (see the citations file).
