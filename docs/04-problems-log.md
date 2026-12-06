# Problems faced

Deliverable 3. Honest log of what actually went wrong (or nearly went wrong) while building this repo, in the order it happened. Each entry says **how it was found**, because a few were caught by re-reading, not by a failing run. Entry 9 is not solved.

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

## 3. SQLite has no ISO-week function, and my first week formula was wrong

* **What went wrong:** the date check for irrigation (check C11) needs the Monday of "ISO year Y, week W". SQLite's `%V` exists only in very recent versions and `%W` is not the ISO week. My first formula, `date(Jan 4, 'weekday 1', '-7 days')`, gives the **wrong Monday when 4 January is itself a Monday** (2021, 2027).
* **Why:** `'weekday 1'` stays on the same day when it is already a Monday, so subtracting 7 days goes back one week too far.
* **Fix:** the week is stored as two integer columns (`iso_year`, `iso_week`) and the Monday is computed with `-((weekday of 4 Jan + 6) % 7) days`, then `+ (week-1)*7 days`.
* **Learned:** do not trust date arithmetic in an unfamiliar SQL dialect; test the edge year.
* **Found by:** re-reading the check before the first run.

## 4. No exclusion constraints in SQLite: overlaps need triggers

* **What went wrong:** "one person cannot own the same plot twice at the same time" and "co-owner shares cannot exceed 100%" cannot be written as a key or a CHECK. PostgreSQL could use an exclusion constraint; SQLite cannot.
* **Fix:** two `BEFORE INSERT` triggers, and a data-quality check (C6) for "shares add up to **exactly** 100", which no insert-time rule can say.
* **Learned:** know which rules the DBMS can enforce itself and which need triggers or checks, and document it (section 6 of the solution document). The trigger for shares is **conservative**: it sums every overlapping row, so some legal combinations of non-overlapping periods are rejected too.
* **Found by:** designing the co-ownership case (A1b2).

## 5. Foreign keys are off by default in SQLite

* **What went wrong:** with SQLite, a script that forgets `PRAGMA foreign_keys = ON` accepts rows that point to nothing, and the database looks perfect.
* **Fix:** the pragma is at the top of the DDL and the loader, and set again on every connection in `run_all.py`. `outputs/constraint_tests.txt` **proves** enforcement (a tenancy for a non-existing person is rejected). A GUI tool opened by a teammate must set it again (the pragma is per connection).
* **Learned:** do not say "the keys work" without a test that tries to break them.
* **Found by:** known pitfall; we added the test on purpose, we did not hit a failure.

## 6. Plot lineage can reach the same ancestor by two paths

* **What went wrong (almost):** if a plot is split and the two pieces are later merged again (a "diamond"), a recursive query that follows the lineage reaches the original plot twice, and its crops would be listed twice with halved shares.
* **Fix:** Query 1 adds up the weights of all paths and groups by plot (`SUM(weight) ... GROUP BY plot_id`), so each ancestor appears once with share 1.0.
* **Proof:** `scripts/run_all.py` builds a small diamond in an in-memory database and checks the result (`outputs/diamond_selftest.txt`). The real sample data has no diamond, so without that test the case would never be exercised.
* **Found by:** thinking about re-merges while writing the query, before running it.

## 7. A check I wrote silently checked nothing

* **What went wrong:** the first draft of check C11 contained a leftover condition (`... AND 0`) in its third part, which made the whole part return zero rows whatever the data. A check that cannot fail looks exactly like a check that passes.
* **Fix:** removed the condition. Every check returns a visible `PASS` line, and the constraint tests show that bad data really is rejected.
* **Learned:** test the tests. A check is only trusted after you have seen it fail on bad data.
* **Found by:** re-reading the SQL file before running it. We then ran C11 against deliberately bad rows (an application on the closed plot A1, a soil sample on A1b1 before it existed, a turn for AC in 2021): it reported all three. That test is now part of `scripts/run_all.py` (`outputs/checks_selftest.txt`).

## 8. Triggers run on INSERT only, not on UPDATE (limitation)

* **What went wrong:** the overlap and "plot exists in this season" rules are `BEFORE INSERT` triggers. An `UPDATE` that moves a start date or a plot id would **bypass** them.
* **Status:** we did not add `BEFORE UPDATE` triggers, to keep the script readable. The data-quality checks (`sql/03_checks.sql`) would still detect most results afterwards. This is a known limit, not a solved problem.

## 9. Not solved: nobody confirmed our assumptions

* **What:** the 18 answers in the solution document are **our assumptions**; there was no real client. Two are risky: "one crop per plot per season" (assumption 10) and "a mid-season split keeps the season's crop on the old plot" (assumption 9).
* **Why not solved:** no access to the cooperative or to the instructor's expectations. If the instructor's surprise rule contradicts one of them, the model changes. `docs/06-change-request-drill.md` prepares the answers for the most likely rules.

## 10. My own test runner failed on the first run

* **What went wrong:** `scripts/run_all.py` crashed with `KeyError: 'Q1a'`. The regular expression that splits the query file expected a space after `-- @Q` but the markers are written `-- @Q1a`.
* **Fix:** two patterns, one for `-- @CHECK C1 ...` blocks and one for `-- @Q1a ...` blocks.
* **Learned:** tooling code has bugs too. After the fix the hand-written expected answers matched on the first complete run, which is only meaningful because they were **written before** looking at the results (see `scripts/run_all.py`, `EXPECTED`).
