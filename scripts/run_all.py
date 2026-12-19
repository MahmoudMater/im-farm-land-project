"""Build the database from scratch, run every check/query/test, save the outputs.

    python3 scripts/run_all.py

Needs only Python 3 (sqlite3 is in the standard library). Steps:
  1. build/farm.db is deleted and rebuilt from sql/01_ddl.sql + sql/02_load_data.sql
  2. sql/03_checks.sql   -> every check must return zero rows  -> outputs/checks.txt
  3. sql/04_queries.sql  -> results saved                       -> outputs/query_results.txt
  4. expected answers, worked out from the sample data and written into this file, are
     compared with the real results of the required queries (and a few more)
                                                              -> outputs/expected_vs_actual.txt
  5. constraint tests: bad inserts and updates that MUST be rejected, each for the
     stated reason                                            -> outputs/constraint_tests.txt
  6. self-test of the lineage query on a "diamond" (split, then re-merge)
  The console output is also saved, with a timestamp, in outputs/run_log.txt.
The script exits with status 1 if anything unexpected happens.
"""
import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SQL, OUT, BUILD = ROOT / "sql", ROOT / "outputs", ROOT / "build"
failures = []
log_lines = [f"run at {datetime.now().isoformat(timespec='seconds')}, SQLite {sqlite3.sqlite_version}"]


def say(*parts):
    line = " ".join(str(x) for x in parts)
    print(line)
    log_lines.append(line)


def connect(path):
    con = sqlite3.connect(path)
    con.execute("PRAGMA foreign_keys = ON")
    return con


def split_blocks(text, marker):
    """Split a SQL file at marker lines -> [(name, title, sql)].
    CHECK blocks start with '-- @CHECK C1 title'; query blocks with '-- @Q1a title'."""
    pattern = r"^-- @CHECK (\S+)[ \t]*(.*)$" if marker == "CHECK" else r"^-- @(Q\S*)[ \t]*(.*)$"
    parts = re.split(pattern, text, flags=re.M)
    return [(parts[i], parts[i + 1].strip(), parts[i + 2].strip()) for i in range(1, len(parts), 3)]


def table(cols, rows):
    if not rows:
        return "(no rows)\n"
    cells = [[("NULL" if v is None else str(v)) for v in r] for r in rows]
    w = [max(len(c), *(len(r[i]) for r in cells)) for i, c in enumerate(cols)]
    line = " | ".join(c.ljust(w[i]) for i, c in enumerate(cols))
    sep = "-+-".join("-" * x for x in w)
    body = "\n".join(" | ".join(r[i].ljust(w[i]) for i in range(len(cols))) for r in cells)
    return f"{line}\n{sep}\n{body}\n({len(rows)} row{'s' if len(rows) != 1 else ''})\n"


def run(con, sql):
    cur = con.execute(sql)
    return [d[0] for d in cur.description], cur.fetchall()


# ---------------------------------------------------------------- 1. build
OUT.mkdir(exist_ok=True)
BUILD.mkdir(exist_ok=True)
db = BUILD / "farm.db"
if db.exists():
    db.unlink()
con = connect(db)
con.executescript((SQL / "01_ddl.sql").read_text(encoding="utf-8"))
con.executescript((SQL / "02_load_data.sql").read_text(encoding="utf-8"))
con.execute("PRAGMA foreign_keys = ON")
fk = con.execute("PRAGMA foreign_key_check").fetchall()
counts = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
          for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()}
say("Database built:", db.relative_to(ROOT))
say("Row counts:", counts)
if fk:
    failures.append(f"foreign_key_check found violations: {fk}")

# ---------------------------------------------------------------- 2. checks
text = []
for name, title, sql in split_blocks((SQL / "03_checks.sql").read_text(encoding="utf-8"), "CHECK"):
    cols, rows = run(con, sql)
    status = "PASS" if not rows else "FAIL"
    if rows:
        failures.append(f"check {name} returned {len(rows)} row(s)")
    text.append(f"[{status}] {name}: {title}\n" + ("" if not rows else table(cols, rows)))
(OUT / "checks.txt").write_text("\n".join(text), encoding="utf-8")
say("\n".join(t.splitlines()[0] for t in text))

# ---------------------------------------------------------------- 3. queries
results = {}
text = [f"Row counts after loading: {counts}\n"]
for name, title, sql in split_blocks((SQL / "04_queries.sql").read_text(encoding="utf-8"), "Q"):
    cols, rows = run(con, sql)
    results[name] = (cols, rows)
    text.append(f"=== {name}: {title}\n{table(cols, rows)}")
(OUT / "query_results.txt").write_text("\n".join(text), encoding="utf-8")

# ---------------------------------------------------------------- 4. expected answers
def proj(name, idx):
    return [tuple(r[i] for i in idx) for r in results[name][1]]


EXPECTED = {
    # (season, grown_on_plot, generations_back, share_of_plot, crop)
    "Q1a": ([0, 1, 2, 3, 4], [
        ("Winter 2023-24", "A1", 2, 1.0, "Wheat"), ("Summer 2024", "A1", 2, 1.0, "Maize"),
        ("Winter 2024-25", "A1b", 1, 1.0, "Faba Beans"), ("Summer 2025", "A1b", 1, 1.0, "Sesame"),
        ("Winter 2025-26", "A1b1", 0, 1.0, "Wheat"), ("Summer 2026", "A1b1", 0, 1.0, "Maize")], True),
    "Q1b": ([0, 1, 2, 3, 4], [
        ("Winter 2023-24", "A1", 2, 0.455, "Wheat"), ("Winter 2023-24", "C1", 1, 0.545, "Potato"),
        ("Summer 2024", "A1", 2, 0.455, "Maize"), ("Summer 2024", "C1", 1, 0.545, "Cotton"),
        ("Winter 2024-25", "A1a", 1, 0.455, "Berseem Clover"), ("Winter 2024-25", "C1", 1, 0.545, "Wheat"),
        ("Summer 2025", "A1a", 1, 0.455, "Maize"), ("Summer 2025", "C1", 1, 0.545, "Cotton"),
        ("Winter 2025-26", "A1a", 1, 0.455, "Wheat"), ("Winter 2025-26", "C1", 1, 0.545, "Berseem Clover"),
        ("Summer 2026", "AC", 0, 1.0, "Cotton")], True),
    "Q1c": ([0, 1, 2, 3, 4], [
        ("Summer 2025", "F1", 2, 1.0, "Maize"), ("Winter 2025-26", "F1a", 1, 0.556, "Wheat"),
        ("Winter 2025-26", "F1b", 1, 0.444, "Berseem Clover"), ("Summer 2026", "F1m", 0, 1.0, "Maize")], True),
    "Q1d": ([0, 1, 2, 3, 4], [
        ("Summer 2025", "G1", 1, 0.833, "Cotton"), ("Summer 2025", "G2", 1, 0.167, "Maize"),
        ("Winter 2025-26", "G1", 1, 0.833, "Wheat"), ("Winter 2025-26", "G2", 1, 0.167, "Faba Beans"),
        ("Summer 2026", "M1", 0, 1.0, "Rice")], True),
    "Q2a": ([0, 1, 2], [(1, "A1b1", 3), (2, "A1b2", 2), (3, "AC", 8), (4, "A3", 5)], True),
    "Q2b": ([0, 1, 2], [(1, "B12", 8), (2, "A3", 5)], True),
    "Q2c": ([0, 1, 2], [], True),
    "Q3": ([0, 1, 2, 3], [
        ("Winter 2023-24", "Nabil Youssef", "Mona Ali", 2), ("Winter 2023-24", "Tarek Salem", "Omar Said", 2),
        ("Summer 2024", "Rania Gaber", "Hoda Mostafa", 2),
        ("Winter 2024-25", "Nabil Youssef", "Mona Ali", 2),
        ("Winter 2025-26", "Nabil Youssef", "Mona Ali", 2), ("Winter 2025-26", "Tarek Salem", "Karim Fathy", 2),
        ("Summer 2026", "Salma Reda", "Dina Farouk", 2)], False),
    "Q4": ([0, 1, 2], [("Samir Adel", 1, 4)], True),
    "Q6": ([0, 1, 2, 3], [
        ("Summer 2025", "A2", "Maize", "Rice"), ("Summer 2025", "B12", "Maize", "Rice"),
        ("Summer 2025", "C2", "Sesame", "(nothing planted)"), ("Winter 2025-26", "A3", "Wheat", "Sugar Beet")], False),
    # lot LOT-S3-1: only C1's 6000 m2 of AC was treated
    "Q7": ([0, 1, 2], [("A2", 7000, 7000), ("A3", 5200, 5200), ("AC", 11000, 6000),
                       ("D1", 9000, 9000), ("D2", 3600, 3600)], True),
    "Q14": ([0], [("Mahmoudiya Feeder",)], True),
    "Q10": ([0, 1, 2, 3], [("A3", 2026, 21, 2)], True),
    "Q11": ([0, 1], [("Summer 2025", "C2")], True),
}
text = []
for name, (idx, expected, ordered) in EXPECTED.items():
    actual = proj(name, idx)
    exp = expected
    ok = actual == exp if ordered else sorted(map(repr, actual)) == sorted(map(repr, exp))
    if not ok:
        failures.append(f"{name}: actual result differs from the expected rows")
    text.append(f"[{'PASS' if ok else 'FAIL'}] {name}  expected {len(exp)} row(s), got {len(actual)}"
                + ("" if ok else f"\n   expected: {exp}\n   actual:   {actual}"))
# Query 1 yields for the part of each source that is now in A1b1
got = [r[7] for r in results["Q1a"][1][:3]]
ok = got == [564, 800, 408]
text.append(f"[{'PASS' if ok else 'FAIL'}] Q1a attributable yields of the first three rows: {got}")
if not ok:
    failures.append("Q1a attributable yields differ")
# Query 13: how many history entries of each kind the land of A1b1 must have
kinds = {}
for r in results["Q13"][1]:
    kinds[r[2]] = kinds.get(r[2], 0) + 1
want = {"crop": 6, "input": 6, "irrigation": 5, "owner": 3, "soil": 4, "tenant": 6}
ok = kinds == want
text.append(f"[{'PASS' if ok else 'FAIL'}] Q13 history entries per kind: {dict(sorted(kinds.items()))}")
if not ok:
    failures.append("Q13 history counts differ")
(OUT / "expected_vs_actual.txt").write_text("\n".join(text) + "\n", encoding="utf-8")
say("\n".join(text))

# ---------------------------------------------------------------- 5. constraint tests
BAD = [  # (title, text that must appear in the error, statement)
    ("foreign key: input lot that does not exist", "FOREIGN KEY",
     "INSERT INTO input_application VALUES (2, 999, '2026-07-01', 10)"),
    ("primary key: second tenant for the same plot and season", "UNIQUE",
     "INSERT INTO tenancy VALUES (2, 3, 1, 100)"),
    ("trigger: co-owner shares on one plot exceed 100%", "exceed 100%",
     "INSERT INTO ownership VALUES (14, 5, '2026-01-01', NULL, 30)"),
    ("trigger on UPDATE: co-owner shares raised to 140%", "exceed 100%",
     "UPDATE ownership SET share_pct = 100 WHERE plot_id = 14 AND person_id = 7"),
    ("trigger: tenancy for a plot that does not exist in that season (A1 was closed in 2024)", "does not exist",
     "INSERT INTO tenancy VALUES (1, 6, 1, 100)"),
    ("trigger on UPDATE: move a tenancy of the closed plot A1 to a later season", "does not exist",
     "UPDATE tenancy SET season_id = 6 WHERE plot_id = 1 AND season_id = 1"),
    ("trigger on UPDATE: move an actual crop to a plot that does not exist then", "does not exist",
     "UPDATE actual_crop SET plot_id = 15 WHERE plot_id = 1 AND season_id = 1"),
    ("trigger: crop plan for a plot that does not exist yet (AC in Winter 2025-26)", "does not exist",
     "INSERT INTO crop_plan VALUES (15, 5, 1)"),
    ("check: impossible date 30 February", "CHECK",
     "INSERT INTO plot VALUES (99, 'X99', 100, '2025-02-30', NULL)"),
    ("check: impossible season date 31 April", "CHECK",
     "INSERT INTO season VALUES (99, 'Bad season', 'SUMMER', '2027-04-31', '2027-10-31')"),
    ("check: plot area must be positive", "CHECK",
     "INSERT INTO plot VALUES (99, 'X99', 0, '2025-01-01', NULL)"),
    ("check: a plot cannot be its own parent", "CHECK",
     "INSERT INTO plot_lineage VALUES (1, 2, 2, 100)"),
    ("check: soil pH outside 0-14", "CHECK",
     "INSERT INTO soil_sample VALUES (99, 2, '2026-06-01', 15.0, 1.0, 2.0)"),
    ("check: harvest before sowing", "CHECK",
     "UPDATE actual_crop SET harvested_on = '2020-01-01' WHERE plot_id = 2 AND season_id = 6"),
    ("check: week 53 in a year that has only 52 weeks (2025)", "CHECK",
     "INSERT INTO irrigation_turn VALUES (1, 2025, 53, 1, 2, 4)"),
    ("primary key: a canal gives two plots the same day in the same week", "UNIQUE",
     "INSERT INTO irrigation_turn VALUES (1, 2026, 21, 1, 2, 4)"),
    ("check: season ends before it starts", "CHECK",
     "INSERT INTO season VALUES (99, 'Bad season', 'WINTER', '2027-05-01', '2027-04-01')"),
    ("unique: two plots with the same code", "UNIQUE",
     "INSERT INTO plot VALUES (99, 'A2', 100, '2025-01-01', NULL)"),
]
text = []


def expect(db, title, statement, message):
    """message=None: the statement must be accepted; otherwise rejected with that text."""
    try:
        db.execute(statement)
        ok, detail = message is None, "accepted"
    except sqlite3.Error as e:
        ok, detail = message is not None and message in str(e), f"rejected: {e}"
    if not ok:
        failures.append(f"constraint test failed: {title} ({detail})")
    text.append(f"[{'PASS' if ok else 'FAIL'}] {title}\n   {detail}")


for title, message, stmt in BAD:
    con.execute("SAVEPOINT t")
    expect(con, title, stmt, message)
    con.execute("ROLLBACK TO t")
    con.execute("RELEASE t")

# ownership rules on a small database of their own, so that only ONE rule can fire
own = connect(":memory:")
own.executescript((SQL / "01_ddl.sql").read_text(encoding="utf-8"))
own.executescript("""
INSERT INTO plot VALUES (1,'P',100,'2020-01-01',NULL);
INSERT INTO person VALUES (1,'A',NULL,NULL),(2,'B',NULL,NULL),(3,'C',NULL,NULL);
INSERT INTO ownership VALUES (1,1,'2020-01-01','2021-12-31',60),(1,2,'2022-01-01',NULL,60);
""")
expect(own, "trigger: the same person owns the same plot twice at once (shares alone are fine)",
       "INSERT INTO ownership VALUES (1,1,'2021-01-01','2021-06-30',10)", "must not overlap")
expect(own, "legal data: an earlier, separate period for the same person is accepted",
       "INSERT INTO ownership VALUES (1,1,'2019-01-01','2019-12-31',10)", None)
expect(own, "trigger on UPDATE: stretching that period into the next one is rejected",
       "UPDATE ownership SET end_date='2020-06-30' WHERE person_id=1 AND start_date='2019-01-01'", "must not overlap")
expect(own, "trigger: a third owner with 41% over both periods is too much",
       "INSERT INTO ownership VALUES (1,3,'2020-01-01',NULL,41)", "exceed 100%")
expect(own, "legal data: a third owner with 40% over both periods is accepted",
       "INSERT INTO ownership VALUES (1,3,'2020-01-01',NULL,40)", None)
expect(own, "setup: a canal for the week test",
       "INSERT INTO canal VALUES (1,'K',10)", None)
expect(own, "legal data: a turn in week 53 of 2026 is accepted",
       "INSERT INTO irrigation_turn VALUES (1,2026,53,1,1,4)", None)

expect(own, "legal data on UPDATE: close an owner's period (totals are exactly 100)",
       "UPDATE ownership SET end_date='2030-12-31' WHERE person_id=3", None)
for title, stmt in [
    ("legal data on UPDATE: change only the rent of a tenancy", "UPDATE tenancy SET rent_egp = rent_egp + 100 WHERE plot_id = 1 AND season_id = 1"),
    ("legal data on UPDATE: change the planned crop", "UPDATE crop_plan SET crop_id = 2 WHERE plot_id = 1 AND season_id = 1"),
    ("legal data on UPDATE: correct a yield", "UPDATE actual_crop SET yield_kg = 2400 WHERE plot_id = 1 AND season_id = 1"),
]:
    con.execute("SAVEPOINT t")
    expect(con, title, stmt, None)
    con.execute("ROLLBACK TO t")
    con.execute("RELEASE t")

# test the test: check C12 must report rows left behind by a change of plot dates
c12 = [sql for n, _, sql in split_blocks((SQL / "03_checks.sql").read_text(encoding="utf-8"), "CHECK") if n == "C12"][0]
con.execute("SAVEPOINT t")
con.execute("UPDATE plot SET registered_on = '2025-01-01' WHERE plot_code = 'A2'")
hits = len(con.execute(c12).fetchall())
con.execute("ROLLBACK TO t")
con.execute("RELEASE t")
if not hits:
    failures.append("check C12 self-test failed")
text.append(f"[{'PASS' if hits else 'FAIL'}] check C12 reports rows after a plot date is changed\n   {hits} rows reported")

# test the test: check C8 must report a crop sown outside its season
c8 = [sql for n, _, sql in split_blocks((SQL / "03_checks.sql").read_text(encoding="utf-8"), "CHECK") if n == "C8"][0]
con.execute("SAVEPOINT t")
con.execute("UPDATE actual_crop SET sown_on = '2019-01-01', harvested_on = NULL WHERE plot_id = 2 AND season_id = 6")
hits = len(con.execute(c8).fetchall())
con.execute("ROLLBACK TO t")
con.execute("RELEASE t")
if hits != 1:
    failures.append("check C8 self-test failed")
text.append(f"[{'PASS' if hits == 1 else 'FAIL'}] check C8 reports a crop sown outside its season\n   {hits} row reported")

# test the test: check C11 must report deliberately bad rows
c11 = [sql for n, _, sql in split_blocks((SQL / "03_checks.sql").read_text(encoding="utf-8"), "CHECK") if n == "C11"][0]
con.execute("SAVEPOINT t")
con.execute("INSERT INTO input_application VALUES (1, 1, '2024-12-01', 5)")      # A1 was closed on 2024-11-01
con.execute("INSERT INTO soil_sample VALUES (99, 13, '2025-01-01', 7, 1, 2)")    # A1b1 did not exist yet
con.execute("INSERT INTO irrigation_turn VALUES (1, 2021, 1, 1, 15, 4)")         # AC did not exist in 2021
found = sorted(r[0] for r in con.execute(c11).fetchall())
con.execute("ROLLBACK TO t")
con.execute("RELEASE t")
ok = found == ["application A1", "irrigation AC", "soil A1b1"]
(OUT / "checks_selftest.txt").write_text(
    f"[{'PASS' if ok else 'FAIL'}] check C11 reports the 3 deliberately bad rows: {found}\n", encoding="utf-8")
if not ok:
    failures.append("check C11 self-test failed")
say("[PASS]" if ok else "[FAIL]", "check C11 self-test")
(OUT / "constraint_tests.txt").write_text("\n".join(text) + "\n", encoding="utf-8")
say("\n".join(t.splitlines()[0] for t in text))
con.close()

# ---------------------------------------------------------------- 6. diamond self-test
mem = connect(":memory:")
mem.executescript((SQL / "01_ddl.sql").read_text(encoding="utf-8"))
mem.executescript("""
INSERT INTO season VALUES (1,'S1','SUMMER','2020-05-01','2020-10-31'),(2,'S2','SUMMER','2021-05-01','2021-10-31'),
                          (3,'S3','SUMMER','2022-05-01','2022-10-31');
INSERT INTO crop VALUES (1,'Rice');
INSERT INTO plot VALUES (1,'P0',100,'2020-01-01','2021-01-01'),(2,'X',60,'2021-01-01','2022-01-01'),
                        (3,'Y',40,'2021-01-01','2022-01-01'),(4,'M',100,'2022-01-01',NULL);
INSERT INTO land_event VALUES (1,'2021-01-01','split',NULL),(2,'2022-01-01','re-merge',NULL);
INSERT INTO plot_lineage VALUES (1,1,2,60),(1,1,3,40),(2,2,4,60),(2,3,4,40);
INSERT INTO actual_crop VALUES (1,1,1,'2020-05-10','2020-09-30',10),(2,2,1,'2021-05-10','2021-09-30',6),
                               (3,2,1,'2021-05-10','2021-09-30',4),(4,3,1,'2022-05-10','2022-09-30',10);
""")
q1 = dict((n, s) for n, _, s in split_blocks((SQL / "04_queries.sql").read_text(encoding="utf-8"), "Q"))["Q1a"]
cols, rows = run(mem, q1.replace("'A1b1'", "'M'"))
got = [(r[0], r[1], r[2], r[3]) for r in rows]
want = [("S1", "P0", 2, 1.0), ("S2", "X", 1, 0.6), ("S2", "Y", 1, 0.4), ("S3", "M", 0, 1.0)]
ok = got == want
text = f"[{'PASS' if ok else 'FAIL'}] diamond self-test: P0 -> (X, Y) -> M. P0 must appear once with share 1.0\n   got {got}\n"
if not ok:
    failures.append("diamond self-test failed")
(OUT / "diamond_selftest.txt").write_text(text, encoding="utf-8")
say(text.splitlines()[0])

say("\nALL GOOD" if not failures else "\nFAILURES:\n  " + "\n  ".join(failures))
(OUT / "run_log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
sys.exit(1 if failures else 0)
