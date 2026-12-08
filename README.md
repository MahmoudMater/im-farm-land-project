# Information Modeling Project: The Plot That Split (Idea 7)

Team project for the Information Modelling course: an E-R model, 3NF relational design, SQL database, sample data and queries for a farming cooperative's land, crop and irrigation history. All data is fictional.

## Run everything

```bash
python3 scripts/run_all.py      # needs only Python 3
```

It rebuilds `build/farm.db` from scratch, runs the 12 data-quality checks and the 14 queries, compares results with the expected answers stored in the script, tries 20 bad inserts and updates that must be rejected (and some legal ones that must be accepted), and writes everything to `outputs/`. Expected final line: `ALL GOOD`.

## E-R diagram

![Logical E-R diagram](docs/images/er-logical.png)

Conceptual version: [docs/images/er-conceptual.png](docs/images/er-conceptual.png). Resolved version: [docs/images/er-resolved.png](docs/images/er-resolved.png). Lineage of the sample plots: [docs/images/lineage.png](docs/images/lineage.png). Source code of all four (Mermaid) and the explanation: [docs/02-er-diagrams.md](docs/02-er-diagrams.md).

## Where things are

| Deliverable | Files |
|---|---|
| 1. Solution document | [docs/01-solution-document.md](docs/01-solution-document.md) |
| 2. Database design | [E-R diagrams](docs/02-er-diagrams.md), [relational model + normalization](docs/03-relational-model-and-normalization.md), [sql/01_ddl.sql](sql/01_ddl.sql) |
| 3. Problems faced | [docs/04-problems-log.md](docs/04-problems-log.md) |
| 4. Data and queries | [sql/02_load_data.sql](sql/02_load_data.sql), [sql/04_queries.sql](sql/04_queries.sql), [outputs/](outputs/) |

Also: [PROJECT.md](PROJECT.md) (requirements and checklist), [ROLES.md](ROLES.md), [citations and AI use](docs/05-citations-and-ai-use.md), [change-request drill](docs/06-change-request-drill.md).

## Study files, one per role (Egyptian Arabic)

1. [Land & Lineage](docs/roles/role-1-land-and-lineage.md)
2. [People & Tenancy](docs/roles/role-2-people-and-tenancy.md)
3. [Crops & Inputs](docs/roles/role-3-crops-and-inputs.md)
4. [Water & Soil](docs/roles/role-4-water-and-soil.md)
5. [Queries & Data](docs/roles/role-5-queries-and-data.md)
6. [Docs & Integration](docs/roles/role-6-docs-and-integration.md)

## Note

The first draft of this repository was produced with an AI assistant. Every team member must read, understand and be able to explain all of it (see the citations file).
