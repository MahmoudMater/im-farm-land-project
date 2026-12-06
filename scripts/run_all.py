"""Build the database from scratch, run every check/query/test, save the outputs.

    python3 scripts/run_all.py

Needs only Python 3 (sqlite3 is in the standard library). Steps:
  1. build/farm.db is deleted and rebuilt from sql/01_ddl.sql + sql/02_load_data.sql
  2. sql/03_checks.sql   -> every check must return zero rows  -> outputs/checks.txt
  3. sql/04_queries.sql  -> results saved                       -> outputs/query_results.txt
  4. expected answers, written BY HAND before running, are compared with the real
     results of the required queries (and a few more)          -> outputs/expected_vs_actual.txt
  5. constraint tests: bad inserts that MUST be rejected        -> outputs/constraint_tests.txt
  6. self-test of the lineage query on a "diamond" (split, then re-merge)
The script exits with status 1 if anything unexpected happens.
"""
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SQL, OUT, BUILD = ROOT / "sql", ROOT / "outputs", ROOT / "build"
failures = []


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
print("Database built:", db.relative_to(ROOT))
print("Row counts:", counts)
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
print("\n".join(t.splitlines()[0] for t in text))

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
    "Q10": ([0, 1, 2, 3], [("A3", 2026, 21, 2)], True),
    "Q11": ([0, 1], [("Summer 2025", "C2")], True),
}
text = []
for name, (idx, expected, ordered) in EXPECTED.items():
    actual = proj(name, idx)
    exp = expected
    ok = actual == exp if ordered else sorted(map(repr, actual)) == sorted(map(repr, exp))
    if not ok:
        failures.append(f"{name}: actual result differs from the hand-written expected rows")
    text.append(f"[{'PASS' if ok else 'FAIL'}] {name}  expected {len(exp)} row(s), got {len(actual)}"
                + ("" if ok else f"\n   expected: {exp}\n   actual:   {actual}"))
(OUT / "expected_vs_actual.txt").write_text("\n".join(text) + "\n", encoding="utf-8")
print("\n".join(text))

# ---------------------------------------------------------------- 5. constraint tests
BAD = [
    ("foreign key: tenant that does not exist",
     "INSERT INTO tenancy VALUES (2, 3, 999, 100)"),
    ("primary key: second tenant for the same plot and season",
     "INSERT INTO tenancy VALUES (2, 3, 1, 100)"),
    ("trigger: same person owns the same plot in overlapping periods",
     "INSERT INTO ownership VALUES (2, 3, '2024-01-01', NULL, 100)"),
    ("trigger: co-owner shares on one plot exceed 100%",
     "INSERT INTO ownership VALUES (14, 5, '2026-01-01', NULL, 30)"),
    ("trigger: tenancy for a plot that does not exist in that season (A1 was closed in 2024)",
     "INSERT INTO tenancy VALUES (1, 6, 1, 100)"),
    ("trigger: crop plan for a plot that does not exist yet (AC in Winter 2025-26)",
     "INSERT INTO crop_plan VALUES (15, 5, 1)"),
    ("check: impossible date 30 February",
     "INSERT INTO plot VALUES (99, 'X99', 100, '2025-02-30', NULL)"),
    ("check: plot area must be positive",
     "INSERT INTO plot VALUES (99, 'X99', 0, '2025-01-01', NULL)"),
    ("check: a plot cannot be its own parent",
     "INSERT INTO plot_lineage VALUES (1, 2, 2, 100)"),
    ("check: soil pH outside 0-14",
     "INSERT INTO soil_sample VALUES (99, 2, '2026-06-01', 15.0, 1.0, 2.0)"),
    ("check: harvest before sowing",
     "INSERT INTO actual_crop VALUES (2, 6, 6, '2026-08-01', '2026-07-01', 10)"),
    ("primary key: a canal gives two plots the same day in the same week",
     "INSERT INTO irrigation_turn VALUES (1, 2026, 21, 1, 2, 4)"),
    ("check: season ends before it starts",
     "INSERT INTO season VALUES (99, 'Bad season', 'WINTER', '2027-05-01', '2027-04-01')"),
    ("unique: two plots with the same code",
     "INSERT INTO plot VALUES (99, 'A2', 100, '2025-01-01', NULL)"),
]
text = []
for title, stmt in BAD:
    con.execute("SAVEPOINT t")
    try:
        con.execute(stmt)
        failures.append(f"constraint test NOT rejected: {title}")
        text.append(f"[FAIL] {title}\n   accepted: {stmt}")
    except sqlite3.Error as e:
        text.append(f"[PASS] {title}\n   rejected: {e}")
    con.execute("ROLLBACK TO t")
    con.execute("RELEASE t")
# control: 100% of A1b2 is already owned, so even +1% must be rejected
con.execute("SAVEPOINT t")
try:
    con.execute("INSERT INTO ownership VALUES (14, 5, '2026-01-01', NULL, 1)")
    failures.append("control insert unexpectedly accepted")
    text.append("[FAIL] control: +1% on a fully owned plot was accepted")
except sqlite3.Error as e:
    text.append(f"[PASS] control: A1b2 is already 100% owned, so +1% is rejected ({e})")
con.execute("ROLLBACK TO t")
con.execute("RELEASE t")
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
print("[PASS]" if ok else "[FAIL]", "check C11 self-test")
(OUT / "constraint_tests.txt").write_text("\n".join(text) + "\n", encoding="utf-8")
print("\n".join(t.splitlines()[0] for t in text))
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
print(text.splitlines()[0])

print("\nALL GOOD" if not failures else "\nFAILURES:\n  " + "\n  ".join(failures))
sys.exit(1 if failures else 0)
