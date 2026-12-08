# Citations and tool use

Project rule 3: *"Any text, diagram or SQL from a tool, a book or a classmate must be understood and cited. You will be asked to explain it."*

## AI assistant

The first full draft of this repository (the sample-data generator, the DDL, the checks, the queries, the test runner, the E-R diagrams, the solution document, the normalization write-ups, the problems log and the per-role study notes) was produced with **Claude (Anthropic's AI assistant, Claude Code)** from the project text and the course material. The team is responsible for it: **every member must read it, understand it, change it where it is wrong, and be able to explain it alone.** The problems log (entries 1-15) records events of that drafting and of a later review of the draft; the team must add its own entries from its own work.

## Course material used

* *Information-Modelling-Project.docx* (project text, idea 7).
* Chapter 1, 2 and 3 lecture slides, from Simsion & Witt, *Data Modeling Essentials*, 3rd ed.: the quality criteria (Ch 1), relational notation and the normal forms (Ch 2), the E-R approach and the must/may sentences (Ch 3).
* Course Sections 2, 4 and 5 (data model quality, normalization, challenge tasks): the notation `TABLE (PK, FK*)`, the recipe "tidy up, remove repeating groups, 2NF, 3NF", the "invent identifiers" argument (Challenge 7) and the "design choice" argument (Challenge 5).

## Technical references

* SQLite documentation: foreign keys and `PRAGMA foreign_keys`, recursive common table expressions (`WITH RECURSIVE`), triggers with `RAISE(ABORT, ...)`, date functions.
* Mermaid documentation: `erDiagram` syntax and cardinality symbols.

## Data

All names, phone numbers, national ids, areas, rents and yields are **fictional** and generated for this project. No real cooperative or person is described.
