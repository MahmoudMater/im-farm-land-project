# Problems faced

Deliverable 3. Seventeen problems met while building, reviewing and testing this repository (the tools used are cited in `05-citations-and-ai-use.md`). Each entry says what went wrong, why, how it was fixed and what we learned. Entry 9 is not solved. `ROLES.md` lists which member presents which entries.

## 1. No PostgreSQL and no diagram renderer on the machine

* **What went wrong:** the first plan (PROJECT.md) proposed PostgreSQL. The machine has no `psql`/`postgres`, and no Graphviz, PlantUML or Mermaid renderer.
* **Why:** nobody checked what tools were installed before choosing.
* **Fix:** use SQLite through Python's standard library (anyone can run `python3 scripts/run_all.py`) and draw the E-R diagrams in Mermaid, which GitHub renders. PROJECT.md was updated.
* **Learned:** pick tools the whole team can run, and say why in the design decisions (D14).
* **Found by:** checking the environment before writing any SQL.

## 2. First rule for "which plots exist in a season" counted a plot twice

* **What went wrong:** the first rule was "registered on or before the season start and closed on or after the season start". On 1 May 2025 plots B1 and B2 are closed and B12 is registered the same day, so **both the old and the new plot** belonged to Summer 2025. A tenant could have been recorded on B1 and on B12 for the same land in the same season.
* **Why:** a day that ends one plot and starts the next was counted on both sides.
* **Fix:** `closed_on > season.start` (strictly greater). A plot closed on the first day of a season belongs to the **previous** seasons only. This is view `v_plot_season` and assumption 9.
* **Learned:** write down who owns the boundary day (an end date is exclusive for plots; for ownership we use an inclusive last day, so the two conventions are documented next to each other).
* **Found by:** working through the sample timeline by hand while writing the generator; the generator now **asserts** that every plot-season of the story agrees with the rule.

## 3. SQLite has no ISO-week function, and the first week formula was wrong

* **What went wrong:** the date check for irrigation (check C11) needs the Monday of "ISO year Y, week W". SQLite's `%V` exists only in very recent versions and `%W` is not the ISO week. The first formula, `date(Jan 4, 'weekday 1', '-7 days')`, gives the **wrong Monday when 4 January is itself a Monday** (2021, 2027).
* **Why:** `'weekday 1'` stays on the same day when it is already a Monday, so subtracting 7 days goes back one week too far.
* **Fix:** the week is stored as two integer columns (`iso_year`, `iso_week`) and the Monday is computed with `-((weekday of 4 Jan + 6) % 7) days`, then `+ (week-1)*7 days`.
* **Learned:** do not trust date arithmetic in an unfamiliar SQL dialect; test the edge year.
* **Found by:** re-reading the check before the first run.

## 4. No exclusion constraints in SQLite: overlaps need triggers

* **What went wrong:** "one person cannot own the same plot twice at the same time" and "co-owner shares cannot exceed 100%" cannot be written as a key or a CHECK. PostgreSQL could use an exclusion constraint; SQLite cannot.
* **Fix:** triggers on insert and update, and a data-quality check (C6) for "shares add up to **exactly** 100", which no insert-time rule can say.
* **Learned:** know which rules the DBMS can enforce itself and which need triggers or checks, and document it (section 6 of the solution document). The first versions of these triggers had two faults: see entries 8 and 12.
* **Found by:** designing the co-ownership case (A1b2).

## 5. Precaution: foreign keys are off by default in SQLite

* **Risk:** with SQLite, a script that forgets `PRAGMA foreign_keys = ON` accepts rows that point to nothing, and the database looks perfect.
* **Fix:** the pragma is at the top of the DDL and the loader, and set again on every connection in `run_all.py`. `outputs/constraint_tests.txt` **proves** enforcement (an application of a lot that does not exist is rejected; see entry 11). A GUI tool opened by a teammate must set it again (the pragma is per connection).
* **Learned:** do not say "the keys work" without a test that tries to break them.
* **Found by:** a known pitfall. Nothing failed; the test was added on purpose.

## 6. Plot lineage can reach the same ancestor by two paths

* **What went wrong (almost):** if a plot is split and the two pieces are later merged again (a "diamond"), a recursive query that follows the lineage reaches the original plot twice, and its crops would be listed twice with halved shares.
* **Why:** lineage is a graph, not a tree. A re-merge gives two paths from the current plot to the same ancestor, and the recursion walks both.
* **Fix:** Query 1 adds up the weights of all paths and groups by plot (`SUM(weight) ... GROUP BY plot_id`), so each ancestor appears once with share 1.0.
* **Proof:** `scripts/run_all.py` builds a small diamond in an in-memory database and checks the result (`outputs/diamond_selftest.txt`). The sample data now also contains one (F1 split and joined again as F1m, Query 1c).
* **Found by:** thinking about re-merges while writing the query, before running it.

## 7. A check silently checked nothing

* **What went wrong:** the first draft of check C11 contained a leftover condition (`... AND 0`) in its third part, which made the whole part return zero rows whatever the data. A check that cannot fail looks exactly like a check that passes.
* **Why:** the third part was rewritten and the old condition was left in. Nothing failed, so nothing pointed at it.
* **Fix:** removed the condition. Every check returns a visible `PASS` line, and the constraint tests show that bad data really is rejected.
* **Learned:** test the tests. A check is only trusted after you have seen it fail on bad data.
* **Found by:** re-reading the SQL file before running it. C11 was then run against deliberately bad rows (an application on the closed plot A1, a soil sample on A1b1 before it existed, a turn for AC in 2021): it reported all three. That test is now part of `scripts/run_all.py` (`outputs/checks_selftest.txt`).

## 8. Triggers ran on INSERT only, so an UPDATE bypassed every rule

* **What went wrong:** the overlap and "plot exists in this season" rules were `BEFORE INSERT` triggers only. An `UPDATE` could raise the shares of A1b2 to 140% or move a tenancy of the closed plot A1 to a later season.
* **Why:** only loading was thought about, not later changes.
* **Fix:** a `BEFORE UPDATE` twin for each trigger, tests for them, and check C12.
* **Learned:** a rule must hold for every way the data can change.
* **Found by:** a review of the draft; the first version of this log had listed it as an open limit.

## 9. Not solved: nobody confirmed our assumptions

* **What:** the 18 answers in the solution document are **our assumptions**; there was no real client. Two are risky: "one crop per plot per season" (assumption 10) and "a mid-season split keeps the season's crop on the old plot" (assumption 9).
* **Why not solved:** no access to the cooperative or to the instructor's expectations. If the instructor's surprise rule contradicts one of them, the model changes. `docs/06-change-request-drill.md` prepares the answers for the most likely rules.

## 10. The test runner failed on its first run

* **What went wrong:** `scripts/run_all.py` crashed with `KeyError: 'Q1a'`. The regular expression that splits the query file expected a space after `-- @Q` but the markers are written `-- @Q1a`.
* **Why:** the pattern was written from memory of the marker format instead of from the file, and it was only run once the whole script was finished.
* **Fix:** two patterns, one for `-- @CHECK C1 ...` blocks and one for `-- @Q1a ...` blocks.
* **Learned:** tooling code has bugs too. Expected answers are stored in `scripts/run_all.py` (`EXPECTED`); the team should re-derive them from the sample data by hand before relying on them.

## 11. Two constraint tests passed for the wrong reason

* **What went wrong:** the "foreign key" test was really rejected by a primary key, and the "ownership overlap" test by the share trigger. Both showed PASS.
* **Why:** a test only asked "was it rejected?", not "why?".
* **Fix:** every test now names the error it expects; the overlap rule is tested on a small database where only that rule can fire.
* **Learned:** a rejected insert proves nothing until you read the error.
* **Found by:** a review of the draft.

## 12. The share trigger rejected legal data

* **What went wrong:** it added up every row that overlapped the new period. An owner with 60% in 2020-21 and another with 60% from 2022 made a third owner with 40% for the whole time look like 160%.
* **Fix:** add up the shares on each date where the total can rise. 40% is now accepted and 41% rejected (both tested).
* **Learned:** test that legal data is accepted, not only that bad data is rejected.
* **Found by:** a review of the draft.

## 13. Query 1 showed the yield of a whole plot as the history of a part of it

* **What went wrong:** for A1b1 the query listed A1's 2,369 kg of wheat, although only 2,000 of A1's 8,400 m2 became A1b1.
* **Why:** "share of P that came from A1" (1.0) was shown, not "share of A1 that is now P" (0.238).
* **Fix:** both shares are carried through the recursion; a new column gives the yield for this land (564 kg), assuming an even yield. Query 7 had the same kind of fault (all of AC marked as treated) and now shows the affected area.
* **Found by:** a review of the draft.

## 14. ISO week 53 was accepted for years that have no week 53

* **What went wrong:** the check allowed weeks 1-53 for every year, so "week 53 of 2025" could be stored.
* **Fix:** week 53 only when 1 January or 31 December of that year is a Thursday.
* **Found by:** a review of the draft.

## 15. Cases promised in the brief were missing from the data

* **What went wrong:** PROJECT.md promised a plot split and later re-joined, and a canal with no turns. Neither existed, and assumption 4 (a mixed split and merge) was never exercised.
* **Fix:** events 5-8 and a canal with no turns, with expected answers for the new cases.
* **Learned:** compare the data with your own list of awkward cases before saying it is done.
* **Found by:** a review of the draft.

## 16. One table still accepted impossible dates

* **What went wrong:** after the date checks were made strict (format test plus a round trip through `julianday`), `season.start_date` and `season.end_date` were missed and kept the old `CHECK (col = date(col))`. On older SQLite versions that accepts 31 April. Section 6 of the solution document also still quoted the old check.
* **Why:** the fix was applied column by column, and the season columns were written in a slightly different style, so a search for the old pattern did not find them.
* **Fix:** the same strict check on both season columns, and a new constraint test that inserts a season starting on 31 April and must be rejected. Honest limit: on the SQLite we run now (3.46) the old check also rejects 31 April, so the test passes with either check; it protects the older versions (3.37) where the problem was seen.
* **Learned:** after a change that must apply "everywhere", search for every form of the old code, and add a test for each table it touches.
* **Found by:** a final audit of the DDL before the discussion.

## 17. A data check hid a known case by name

* **What went wrong:** check C8 ("every crop plan has an actual crop") would have reported the fallow plot C2 in Summer 2025, so it excluded that plot and season **by name**. A check that skips a named row can hide a real error with the same shape, and it looks like the test was bent to pass.
* **Why:** the check mixed two things: an error (wrong data) and a normal business case (land left fallow). Fallow land is not an error; Q6 and Q11 already report it.
* **Fix:** C8 now tests a real rule that must hold for every row: an actual crop is sown inside its own season. A self-test in the runner moves one sowing date outside its season and proves C8 reports it.
* **Learned:** a check must hold for all rows with no exceptions; a normal business case belongs in a query, not in a check.
* **Found by:** a final audit of `sql/03_checks.sql`.
