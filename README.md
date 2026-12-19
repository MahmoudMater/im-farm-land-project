# The Plot That Split — Idea 7

**New here? Read [docs/Project_Overview.pdf](docs/Project_Overview.pdf) first:** a 13-page plain-language introduction to the whole project.

Information Modelling team project: an E-R model, a 3NF relational design, a runnable SQLite database with sample data and the queries that prove it works, plus the system design bonus. All data is fictional.

## Run everything

```bash
python3 scripts/run_all.py      # Python 3 only, nothing to install
```

It rebuilds `build/farm.db` from scratch, runs the 12 data-quality checks and the 14 queries (19 result sets), compares results with the expected answers stored in the script, runs 31 constraint tests (bad inserts and updates that must be rejected, legal ones that must be accepted) and self-tests that prove checks C8, C11, C12 and Query 1 catch bad data, and writes everything to `outputs/`. Expected final line: `ALL GOOD`.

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

Conceptual version: [docs/images/er-conceptual.png](docs/images/er-conceptual.png). Resolved version: [docs/images/er-resolved.png](docs/images/er-resolved.png). Lineage of the sample plots: [docs/images/lineage.png](docs/images/lineage.png). Source code of all four (Mermaid) and the explanation: [docs/02-er-diagrams.md](docs/02-er-diagrams.md).

## Team and study guides

Who presents which part: [ROLES.md](ROLES.md). Each member has a study guide (PDF) with their part in depth, the whole model in short and likely discussion questions: [docs/study-guides/](docs/study-guides/). Older notes per role, in Egyptian Arabic: [docs/roles/](docs/roles/).

## Note

The first draft of this repository was produced with an AI assistant. Every team member must read, understand and be able to explain all of it (see the citations file).
