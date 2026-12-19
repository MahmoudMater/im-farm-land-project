"""Builds one study guide (PDF) per team member in docs/study-guides/.

SQL, query results, assumptions, decisions, problems and change-request
examples are read from the repository files, so a guide always matches the
code. Only the explanations and the discussion questions are written here.
Needs Google Chrome (or Chromium) for the HTML -> PDF step.
Run:  python3 scripts/run_all.py && python3 scripts/build_study_guides.py
"""
import html
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "study-guides"
IMG = ROOT / "docs" / "images"
FIG = ROOT / "docs" / "system-design" / "diagrams"
read = lambda p: (ROOT / p).read_text(encoding="utf-8")
esc = html.escape

# ------------------------------------------------------------------ sources
DDL = read("sql/01_ddl.sql")
QUERIES = dict((m.group(1), (m.group(2).strip(), m.group(3).strip())) for m in re.finditer(
    r"-- @(Q\w+) ([^\n]*)\n(.*?)(?=\n-- @Q|\Z)", read("sql/04_queries.sql"), re.S))
CHECKS = dict((m.group(1), (m.group(2).strip(), m.group(3).strip())) for m in re.finditer(
    r"-- @CHECK (C\d+) ([^\n]*)\n(.*?)(?=\n-- @CHECK|\Z)", read("sql/03_checks.sql"), re.S))
RESULTS = dict((m.group(1), m.group(2).rstrip()) for m in re.finditer(
    r"=== (Q\w+):[^\n]*\n(.*?)(?=\n=== |\Z)", read("outputs/query_results.txt"), re.S))
SOL = read("docs/01-solution-document.md")
NORM = read("docs/03-relational-model-and-normalization.md")
PROB = read("docs/04-problems-log.md")
DRILL = read("docs/06-change-request-drill.md")


def ddl_block(kind, name):
    m = re.search(rf"CREATE {kind} {name}\b.*?(?:\n\);|\nEND;|;\n\n)", DDL, re.S)
    if not m:
        raise SystemExit(f"not found in DDL: {kind} {name}")
    return m.group(0).strip()


def table_row(prefix):
    """A row of a markdown table in the solution document whose first cell is prefix."""
    m = re.search(rf"^\| {re.escape(prefix)} \|(.*)\|$", SOL, re.M)
    if not m:
        raise SystemExit(f"row not found: {prefix}")
    return [c.strip() for c in m.group(1).split("|")]


def section(text, start, stop):
    a = text.index(start)
    b = text.index(stop, a + len(start)) if stop else len(text)
    return text[a:b].strip()


def problem(n):
    return section(PROB, f"## {n}. ", f"## {n + 1}. " if f"## {n + 1}. " in PROB else None)


def drill(n):
    nxt = f"## Worked example {n + 1}:"
    return section(DRILL, f"## Worked example {n}:", nxt if nxt in DRILL else "## Questions the instructor")


# ------------------------------------------------------------------ tiny markdown
def inline(s):
    s = esc(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?!\w)", r"<i>\1</i>", s)
    s = re.sub(r"&lt;ins&gt;(.*?)&lt;/ins&gt;", r"<u>\1</u>", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    return s.replace("\\*", "*")


def md(text, shift=1):
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            j = i + 1
            while not lines[j].startswith("```"):
                j += 1
            out.append("<pre>" + esc("\n".join(lines[i + 1:j])) + "</pre>")
            i = j + 1
            continue
        if ln.startswith("#"):
            lvl = min(len(ln) - len(ln.lstrip("#")) + shift, 6)
            out.append(f"<h{lvl}>{inline(ln.lstrip('#').strip())}</h{lvl}>")
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                if not re.match(r"^\|[\s\-|:]+\|$", lines[i]):
                    rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append(tbl(rows[0], rows[1:], raw=False))
            continue
        elif re.match(r"^\s*[*-] ", ln):
            items = []
            while i < len(lines) and re.match(r"^\s*[*-] ", lines[i]):
                items.append(inline(re.sub(r"^\s*[*-] ", "", lines[i])))
                i += 1
            out.append("<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>")
            continue
        elif ln.strip():
            para = [ln]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"^(#|\||```|\s*[*-] )", lines[i + 1]):
                i += 1
                para.append(lines[i])
            out.append(f"<p>{inline(' '.join(para))}</p>")
        i += 1
    return "\n".join(out)


def tbl(head, rows, raw=True):
    f = (lambda x: x) if raw else inline
    return ("<table><thead><tr>" + "".join(f"<th>{f(h)}</th>" for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{f(c)}</td>" for c in r) + "</tr>" for r in rows)
            + "</tbody></table>")


def sql(s):
    return f'<pre class="sql">{esc(s)}</pre>'


def result(q):
    lines = [ln for ln in RESULTS[q].splitlines() if ln.strip()]
    if lines == ["(no rows)"]:
        return '<p class="out"><i>(no rows — the correct answer)</i></p>'
    cells = lambda ln: [esc(c.strip()) for c in ln.split("|")]
    count = lines[-1] if lines[-1].startswith("(") else ""
    body = [cells(ln) for ln in lines[2:] if not ln.startswith("(")]
    return '<div class="out">' + tbl(cells(lines[0]), body) + f"<div class=\"cnt\">{esc(count)}</div></div>"


def fig(path, caption, width="100%"):
    return (f'<figure><img src="{path.as_uri()}" style="max-width:{width}"/>'
            f"<figcaption>{caption}</figcaption></figure>")


def box(title, body, cls="note"):
    return f'<div class="box {cls}"><div class="box-t">{title}</div>{body}</div>'


# ------------------------------------------------------------------ team
TEAM = [
    ("Mohamed Ibrahim", "Land & Lineage", "Q1", "Land Registry · Strategy + Factory Method · critical flow"),
    ("Mahmoud Matter", "People, Ownership & Tenancy", "Q3", "Tenure · API Gateway · roles and security"),
    ("Sarah Mahmoud", "Seasons & Crops", "—", "Agronomy · Observer · events on the bus"),
    ("Mariam Mohamed", "Inputs, Recall & Sample Data", "—", "Inputs & Recall · Repository · synchronous calls"),
    ("Radwa Yousry", "Water & Soil", "Q2", "Water & Soil · Database per Service · architecture"),
    ("Mohamed Salah", "Model Integrity & Testing", "—", "Land History · State · table ownership, cross-service query"),
]


def common():
    """The whole model in short: the same pages in every guide."""
    areas = [
        ("Land & Lineage", "plot, land_event, plot_lineage", "Mohamed Ibrahim"),
        ("People & Tenancy", "person, ownership, tenancy", "Mahmoud Matter"),
        ("Seasons & Crops", "season, crop, crop_plan, actual_crop", "Sarah Mahmoud"),
        ("Inputs & Recall", "input_product, input_lot, input_application", "Mariam Mohamed"),
        ("Water & Soil", "canal, irrigation_turn, soil_sample", "Radwa Yousry"),
        ("Integrity & Testing", "E-R diagrams, 3NF, views, runner, outputs", "Mohamed Salah"),
    ]
    rules = section(SOL, "| Business rule | Enforced by |", "Limits:")
    return f"""
<h1 class="part" style="page-break-before:auto;margin-top:18pt">Part A — The whole model in short</h1>
<p class="lead">Every member must be able to explain the whole model. Read these pages until you can tell the story
without looking: the problem, the one design idea, the 16 tables, the three required queries and where each rule is enforced.</p>
<h2>1. The story and the one design idea</h2>
<p>A farming cooperative manages thousands of plots. Plots are <b>split between heirs</b>, <b>merged by buyers</b>,
<b>rented per season</b>, <b>planted</b> with a different crop each season, <b>irrigated</b> from shared canals on a weekly
turn schedule and <b>tested</b> for soil. To advise a farmer, the cooperative needs the full history of the exact piece of
land, even after its boundaries changed.</p>
{box("The design idea everything rests on (decision D1)",
     "<p><b>A plot is never edited when its boundary changes.</b> The old plot is <i>closed</i> on the event date, the new plots are "
     "<i>registered</i> on the same date, and <code>plot_lineage</code> records how many m² of each parent went into each child, in which "
     "<code>land_event</code>. A recursive query walks that table backwards, so the history of the land that is now plot P is never lost.</p>", "key")}
<h2>2. Sixteen tables in five business areas</h2>
{tbl(["Area", "Tables", "Ask first"], areas)}
<p>Everything is in <b>3NF</b>: every non-key column depends on the key, the whole key and nothing but the key. Seven
<b>intersection entities</b> resolve the many-to-many relationships of the story: OWNERSHIP, TENANCY, CROP PLAN, ACTUAL CROP,
INPUT APPLICATION, IRRIGATION TURN and PLOT LINEAGE.</p>
{fig(IMG / "er-logical.png", "Logical E-R diagram: every table, its primary key (PK) and foreign keys (FK).")}
<h2>3. The three required queries</h2>
{tbl(["#", "Question from the brief", "How we answer it", "Sample answer"], [
        ["Q1", "Crop history of the land that is now plot P, before it was split",
         "Recursive CTE over <code>plot_lineage</code> from P back to every ancestor, carrying two area shares; joined to <code>actual_crop</code>",
         "A1b1: 6 seasons, 3 of them on the older plots A1 and A1b"],
        ["Q2", "Plots irrigated from canal C in week W",
         "Equality on <code>irrigation_turn(canal, iso_year, iso_week)</code>",
         "Nasr Canal, 2026-W21: A1b1, A1b2, AC, A3"],
        ["Q3", "Farmers who rented two plots from the same owner in the same season",
         "<code>tenancy</code> joined to the owner at the season start, <code>GROUP BY</code> season, farmer, owner, <code>HAVING COUNT(DISTINCT plot) ≥ 2</code>",
         "7 rows, e.g. Tarek Salem rented A1b1 and A1b2 from Karim Fathy"],
    ])}
<p>Eleven more queries (Q4–Q14) prove the awkward cases: one person who is both owner and tenant, plan versus actual,
a fertilizer-lot recall traced through splits, soil history before a split, a plot on two canals, fallow land, rent split
between co-owners, the full history of one piece of land, and a canal with no turns.</p>
<h2>4. Where each rule is enforced</h2>
{md(rules)}
<h2>5. Run it and read the evidence</h2>
<pre>python3 scripts/run_all.py      # rebuilds build/farm.db, prints ALL GOOD</pre>
<p>It loads <code>sql/01_ddl.sql</code> and <code>sql/02_load_data.sql</code>, runs the 12 checks (each must return zero rows), the queries
with their expected answers, 31 constraint tests (bad data rejected for the right reason, legal data accepted) and self-tests
that prove the checks can fail. Everything is saved in <code>outputs/</code>. SQLite has foreign keys <b>off</b> by default, so the
runner turns on <code>PRAGMA foreign_keys = ON</code> on every connection.</p>
<h2>6. The surprise change request: the 7-step answer</h2>
<ol><li>Say the new rule in one sentence and which <b>assumption</b> it breaks.</li>
<li><b>Entity classes</b> that change their definition, that are new, that stay.</li>
<li><b>Relationships</b> (R1–R20) whose must/may or one/many changes.</li>
<li><b>Tables</b>: new tables, changed keys, new columns, triggers. Say what stays the same.</li>
<li><b>Queries and checks</b> to rewrite.</li>
<li><b>Existing data</b>: how it is migrated.</li>
<li>Only then: "and now I would change the DDL", and show the SQL.</li></ol>
<h2>7. The bonus in short (any member may be asked about any part)</h2>
{tbl(["Service", "Owns", "Pattern explained by its owner"], [
    ["Land Registry", "plot, land_event, plot_lineage", "Strategy + Factory Method: split / merge / re-divide chosen from the counts of parents and children"],
    ["Tenure", "person, ownership, tenancy", "API Gateway: one door for 3 clients and 7 roles; token, role, rate limit, audit"],
    ["Agronomy", "season, crop, crop_plan, actual_crop", "Observer: one PlotSplitRecorded, five listeners that do not know each other"],
    ["Inputs & Recall", "input_product, input_lot, input_application", "Repository: the recursive lineage SQL hidden behind one interface"],
    ["Water & Soil", "canal, irrigation_turn, soil_sample", "Database per Service: each service writes only its own tables"],
    ["Land History", "no source table (a read model)", "State: a closed plot refuses close() and split()"]])}
<ul><li><b>Sync or event?</b> A call is synchronous only when its answer is needed before the user's change can be saved (e.g. Tenure → Agronomy: does this season exist?). Everything else is an event on the bus.</li>
<li><b>Cross-service query (Query 1):</b> Land History keeps a copy of lineage + crops built from events, so Query 1 is one local SELECT; <code>as_of</code> shows freshness, <code>?fresh=true</code> asks the two services directly, a nightly job reconciles.</li>
<li><b>Critical flow:</b> the registrar splits A1 → A1a + A1b. Land Registry writes the plots, the event, the lineage and the outbox message in one transaction and replies 201; Tenure, Agronomy, Water &amp; Soil, Land History and the Notifier react to <code>PlotSplitRecorded</code>. If one of them is down, the event waits and is redelivered; nightly checks (C5, C11, C12) catch anything missed.</li>
<li><b>Security:</b> roles checked at the gateway and again inside each service; rows filtered by the farmer's person_id; rent hidden per field; a split needs a second registrar.</li></ul>
<h2>8. Who presents what</h2>
{tbl(["Member", "Core area", "Required query", "Bonus"], [list(t) for t in TEAM])}
"""


# ------------------------------------------------------------------ members
M = {}

M["Mohamed Ibrahim"] = dict(
    area="Land & Lineage",
    pitch="I own the heart of the story: how a plot splits and merges without losing its past. Plots are closed, never edited; "
          "<code>plot_lineage</code> records how many m² of which parent went into which child in which land event, and the "
          "recursive Query 1 walks back through it to give the crop history of the land that is now plot P.",
    tables=[("TABLE", "plot", "One piece of land with one boundary and one area, for as long as that boundary does not change. "
             "<code>plot_code</code> is the human name (unique); <code>closed_on</code> NULL means it still exists. A split or a merge "
             "<b>closes</b> it; it is never updated. <code>closed_on</code> is exclusive: it is the event day, when the new plots already exist."),
            ("TABLE", "land_event", "One occasion on which land was re-divided: date, reason (inheritance, sale and merge) and the deed "
             "number if known. There is deliberately <b>no</b> <code>event_type</code> column: split, merge or mixed is derived by counting "
             "parents and children (decision D4)."),
            ("TABLE", "plot_lineage", "The history itself. One row = \"this many m² of the parent became part of the child in this event\". "
             "Composite key (event, parent, child). Two foreign keys point to the same table <code>plot</code>. A split has one parent and "
             "several children; a merge several parents and one child; event 8 has two of each."),
            ("VIEW", "v_plot_ancestry", "Every plot with every older plot its land came from (itself included). <code>UNION</code> "
             "(not <code>UNION ALL</code>) removes duplicates when a piece is re-merged.")],
    queries=[("Q1a", "Start at A1b1 (depth 0). Each recursive step joins <code>plot_lineage</code> on <code>child_plot_id</code> to climb one "
              "generation. Two weights are multiplied along the path: <b>weight</b> = part of A1b1 that came from that ancestor "
              "(transferred ÷ child area) and <b>fwd_w</b> = part of the ancestor that is now in A1b1 (transferred ÷ parent area). "
              "<code>land</code> sums the weights per plot, which also fixes the diamond case. Then every ancestor's <code>actual_crop</code> is listed. "
              "Example: A1 was 8,400 m², A1b1 is 2,000 m², so 0.238 of A1's 2,369 kg of wheat = 564 kg belongs to this land."),
             ("Q1b", "AC was formed by merging A1a (from the A1 split) with C1, in the middle of a season. AC has two ancestor lines, so "
              "each season shows two crops; <code>share_of_plot</code> 0.455 + 0.545 = 1."),
             ("Q1c", "The diamond: F1 split into F1a and F1b, then they were joined again as F1m. F1 is reached by two paths but appears "
              "<b>once</b> with share 1.0, because the weights of both paths are summed and grouped by plot."),
             ("Q1d", "Event 8 is a split and a merge at once: G1 and G2 were re-divided into M1 and M2. M1 has 5,000 m² from G1 and 1,000 m² from G2.")],
    checks=[("C1", "Area is never lost: all of a parent's area goes somewhere."),
            ("C2", "A child's area is fully explained by what flowed into it."),
            ("C3", "Dates agree: the parent closes and the child starts on the event date."),
            ("C4", "No plot is closed without a land event that explains it.")],
    assumptions=[1, 2, 3, 4], decisions=["D1", "D2", "D3", "D4"], rels=["M7", "R6", "R7", "R8"],
    figs=[(IMG / "lineage.png", "The sample lineage: every arrow is one row of plot_lineage, with the area in m².")],
    problems=[6, 13], drill=5,
    bonus=f"""
<h3>Your service: Land Registry</h3>
{tbl(["Responsibility", "Tables it owns", "Main operations"], [["Records every change to the land itself, and is the only writer of plot lineage.",
     "plot, land_event, plot_lineage", "register plot · record land event (split, merge, mixed) · close plot · ancestry of a plot"]])}
<p>It publishes <code>PlotRegistered</code>, <code>PlotSplitRecorded</code> and <code>PlotMergedRecorded</code>. Other services ask it
synchronously whether a plot exists on a date (<code>GET /plots/{{id}}/status</code>, <code>GET /plots?ids=</code>).</p>
<h3>Your pattern: Strategy + Factory Method (object-oriented)</h3>
{fig(FIG / "Figure-2-Strategy-and-factory.png", "Figure 2 of the bonus: the three shapes a land event can take.", "92%")}
<p><b>Problem in our story.</b> We store no <code>event_type</code> (decision D4), but the service must behave differently: a split must balance
the children against the parent (check C1), a merge the parents against the child (C2), and event 8 does both at once.</p>
<p><b>Where.</b> In Land Registry: <code>LandChangeService</code> asks <code>LandEventFactory</code> for a strategy; the factory looks at the
<b>counts</b> of parents and children and returns <code>SplitStrategy</code> (1 → n), <code>MergeStrategy</code> (n → 1) or
<code>RedivideStrategy</code> (n → m). Every strategy fills the same <code>AreaLedger</code> and calls <code>assertBalanced</code>, so the rule
"nothing is lost" is written once. A new shape later = one new class, no <code>if/else</code> in the service.</p>
<p><b>Strategy</b> = a family of interchangeable algorithms behind one interface. <b>Factory Method</b> = one place decides which class to create.</p>
<h3>Your extra part: the critical flow — split a plot between two heirs</h3>
{fig(FIG / "Figure-6-Critical-flow.png", "Figure 6: splitting A1 (8,400 m²) into A1a (5,000 m²) and A1b (3,400 m²).")}
<ol><li>The registrar clicks <b>Split</b> in the admin console. The API Gateway checks the token and the registrar role and writes the audit entry.</li>
<li>Land Registry checks 5,000 + 3,400 = 8,400 (C1) and, in <b>one local transaction</b>, closes A1, creates A1a and A1b, writes the
<code>land_event</code> row and two <code>plot_lineage</code> rows, plus <code>PlotSplitRecorded</code> into an <b>outbox</b> table.</li>
<li>It replies <code>201</code>, with <i>ownership: pending</i>.</li>
<li>A relay publishes the event. Tenure creates the heirs' owner rows; Agronomy keeps the current season on A1 (assumption 9);
Water &amp; Soil stops A1's future turns; Land History extends its projection; the Notifier texts the heirs.</li></ol>
<h4>If a service is down</h4>
{tbl(["Service down", "What the user sees", "What protects the data"], [
    ["API Gateway", "The request never arrives; the client retries.", "Nothing is written."],
    ["Land Registry", "Split refused with 503.", "Nothing is written: the transaction never opened."],
    ["Event bus", "Split saved, reply 201.", "The event waits in the outbox and is published in order when the bus returns."],
    ["Tenure", "Split saved; ownership: pending.", "The event is redelivered; nightly check C5 reports plots with no owner."],
    ["Agronomy", "Next season's plan cannot be entered yet.", "Redelivered; the old plot's crop history is untouched."],
    ["Water & Soil", "The closed plot still has next week's turns.", "Redelivered; check C11 refuses a turn on a closed plot."],
    ["Land History", "Query 1 is slower (the ?fresh=true path).", "The projection is rebuilt from the retained events."],
    ["Notifier / SMS", "Nobody is texted.", "Retried with backoff; a notice never blocks a legal land change."]])}
""",
    qa=[("Why not just update the area of the plot when it is split?",
         "Because the old boundary and everything that happened on it would be lost. Query 1 needs the old plots (decision D1). We close and create instead."),
        ("Why is lineage a separate table and not a parent_plot_id column in plot?",
         "A merge has two or more parents; one column cannot hold them — that is a repeating group, against 1NF. Each link also needs its own area (D2)."),
        ("Why store the area transferred and not a percentage?",
         "Percentages can be calculated from areas but not the other way round, and with areas checks C1 and C2 prove that no m² is lost (D3)."),
        ("How do you know whether an event is a split or a merge?",
         "Count the rows: one parent and many children = split; many parents and one child = merge; both many = re-division (event 8). Storing a type would be a second copy that can disagree (D4)."),
        ("What is the primary key of plot_lineage and why?",
         "(event_id, parent_plot_id, child_plot_id). Each row says how much of a parent went to a child in one event. Be ready for the follow-up: because a parent is closed by exactly one event, parent → event, so (parent, child) alone would already be unique. We keep event_id in the key so every row is grouped by its event; all three are key columns, so no non-key column depends on part of the key and 3NF holds. Saying this clearly shows you understand keys."),
        ("Explain WITH RECURSIVE in Query 1.",
         "The anchor row selects plot P with weight 1. The recursive part joins plot_lineage on child = current plot to get its parents and multiplies the weights. It stops when a plot has no parent."),
        ("What is the 'diamond' problem and how is it solved?",
         "If a plot is split and the parts are merged again, the original is reached by two paths. We SUM the weights per plot and GROUP BY plot_id, so it appears once with share 1.0 (Q1c, and a self-test in the runner)."),
        ("What is the difference between share_of_plot and share_of_source?",
         "share_of_plot = how much of P came from that ancestor; share_of_source = how much of the ancestor is now inside P. The second one is used to give the yield that belongs to this land (564 kg of A1's 2,369 kg)."),
        ("A plot is split in the middle of a season. Which plot has that season's crop?",
         "The old plot (assumption 9). The new plots start in the next season. That is why A1a was harvested on 31 March 2026 after it was closed on 15 March."),
        ("Which 'must' sentence cannot be enforced by a foreign key?",
         "'Each LAND EVENT must consist of one or more PLOT LINEAGEs' — a foreign key cannot force a child row to exist. Today no check finds an event with zero lineage rows; it would be one more check with NOT EXISTS, like C4. C1–C4 cover the areas and dates of the rows that do exist."),
        ("Change request: inheritance shares are 1/3 each. Can you store that?",
         "Not exactly with share_pct as a whole number. Replace it with parts out of a fixed total (e.g. 24ths) or numerator/denominator; update the two share triggers, check C6 and Q12."),
        ("In the bonus, why is the split one transaction with an outbox?",
         "Closing A1, creating A1a/A1b, the event row, the lineage rows and the event message must all happen or none. A half split breaks C1; the outbox makes 'saved but never announced' impossible.")],
)

M["Mahmoud Matter"] = dict(
    area="People, Ownership & Tenancy",
    pitch="I own who holds the land: one <code>person</code> table for everybody, ownership as periods with shares (co-owners), and "
          "tenancy per plot per season. I answer required Query 3, and I own the triggers that stop overlapping ownership and shares above 100%.",
    tables=[("TABLE", "person", "One human being known to the cooperative, whatever role they play. Owner and tenant are <b>roles</b> played "
             "through other tables, not kinds of person, because one person can be both (Samir Adel owns B12 and rents other plots — Q4). "
             "<code>national_id</code> is a candidate key that may be unknown, so it is <code>UNIQUE</code> but nullable."),
            ("TABLE", "ownership", "One period during which one person owned one plot with one share. Key (plot, person, start_date): the same "
             "person may own the same plot again later. <code>end_date</code> is the last day owned (inclusive), NULL = still owner. "
             "<code>share_pct</code> 1–100 allows co-owners (A1b2 has two)."),
            ("TABLE", "tenancy", "The renting of one plot to one tenant for one season. Key (plot_id, season_id) = <b>one tenant per plot per "
             "season</b>, enforced by the primary key alone. <code>tenant_id</code> is a foreign key to person."),
            ("TRIGGER", "trg_ownership_no_overlap", "Rejects a second period of the same person on the same plot that overlaps an existing one. "
             "Two periods overlap when each starts before the other ends; NULL end = '9999-12-31'."),
            ("TRIGGER", "trg_ownership_share_limit", "On no date may the shares on one plot exceed 100%. The total can only rise on a date where "
             "an ownership starts, so only those dates are tested. Each trigger also has an <code>_upd</code> twin for UPDATE (problem 8).")],
    queries=[("Q3", "For every tenancy, find the owner(s) of that plot <b>on the first day of the season</b> (start ≤ season start ≤ end). "
              "Exclude renting from yourself. Group by season, farmer and owner, and keep groups with at least two <b>distinct</b> plots. "
              "A co-owned plot counts once for each owner (assumption 18)."),
             ("Q4", "Two <code>EXISTS</code> tests: the person appears in ownership and in tenancy. Proves why owner and tenant are roles, not tables."),
             ("Q12", "Rent of each tenancy multiplied by each owner's share ÷ 100, summed per owner per season. Co-owners split the rent.")],
    checks=[("C5", "Every plot has an owner from the day it is registered (the 'must' side of R1)."),
            ("C6", "Shares add up to exactly 100 on every date an ownership starts. A trigger can only say 'not above 100'."),
            ("C7", "No gap in ownership: an owner on the first day and on the day before closing.")],
    assumptions=[5, 6, 7, 15, 16, 17, 18], decisions=["D5", "D6", "D7"], rels=["M1", "M2", "R1", "R2", "R3", "R4", "R5"],
    figs=[], problems=[4, 8, 11, 12], drill=2,
    bonus=f"""
<h3>Your service: Tenure</h3>
{tbl(["Responsibility", "Tables it owns", "Main operations"], [["Knows who holds a plot at any date, as owner with a share or as tenant for a season.",
     "person, ownership, tenancy", "register person · record ownership transfer · record tenancy · owners at a date · tenants of a season"]])}
<p>It calls Agronomy synchronously (<code>GET /seasons/{{id}}</code>) because a tenancy cannot be saved for a season that does not exist. It
listens to <code>PlotSplitRecorded</code> (to create the heirs' owner rows) and publishes <code>OwnershipChanged</code>.</p>
<h3>Your pattern: API Gateway (architectural)</h3>
{fig(FIG / "Figure-1-System-architecture.png", "Figure 1: the gateway is the only door between the clients and the six services.")}
<p><b>Problem in our story.</b> Three clients (office web, field mobile, admin console), seven roles, and a land event that must be attributable
to a named registrar.</p>
<p><b>Where.</b> The single entry point. It validates the token with the identity provider, checks the role against the route, rate-limits the
field app and writes an audit entry for every write. Without it, six services would repeat the same login code and the audit trail would have six shapes.</p>
<h3>Your extra part: roles and security</h3>
{tbl(["Role", "May see", "May do"], [
    ["Registrar", "All plots, events, lineage, ownership", "Register plots, record land events, close plots, record ownership; confirms a second registrar's split"],
    ["Agronomist", "Plots, seasons, plans, crops, yields, soil, inputs", "Open seasons, plan crops, record sowing and harvest"],
    ["Irrigation officer", "Canals, turn schedule, plots served", "Define canals, schedule and move turns"],
    ["Field data entry", "Plots on today's work list only", "Record an application or a soil sample; cannot change land, ownership or rent"],
    ["Farmer (tenant)", "Own tenancies, their crops, turns, soil summary", "Read only; may dispute a record"],
    ["Owner", "Own plots, own share, rent received", "Read only; download a statement"],
    ["Auditor / recall officer", "Everything, including rent and lots", "Read only; issues a recall"]])}
<ul><li><b>At the gateway:</b> token validated, role checked against the route, every write audited (person, route, payload hash, time).</li>
<li><b>Inside each service:</b> the service owns the rules of its own operations (only a registrar may <code>POST /plots/{{id}}/split</code>).</li>
<li><b>Per row:</b> a farmer's token carries his <code>person_id</code>; Tenure resolves which plots he may see and each repository filters by that set.</li>
<li><b>Per field:</b> rent and shares never reach field staff or another tenant.</li>
<li><b>Two-person rule:</b> a split is irreversible, so a second registrar confirms it, and it is audited with the deed reference.</li></ul>
""",
    qa=[("Why one person table and not OWNER and FARMER tables?",
         "One person can be both (Samir Adel, Q4). Two tables would copy his name and phone, and the copies could disagree (D5)."),
        ("Why does ownership have start_date in its primary key?",
         "The same person can own the same plot again after selling it. Without the date, the second period would break the key."),
        ("Why can tenancy use (plot_id, season_id) as key?",
         "Our rule is one tenant per plot per season (assumptions 6, 7). The key enforces that rule with no trigger."),
        ("How do you detect that two periods overlap?",
         "A.start ≤ B.end AND B.start ≤ A.end, with a missing end treated as '9999-12-31'."),
        ("Why is there a trigger and also check C6 for shares?",
         "At insert time the shares are often still incomplete (the second co-owner is not entered yet), so the trigger can only say '≤ 100'. 'Exactly 100' is checked on the complete data by C6."),
        ("Why does every trigger have an UPDATE twin?",
         "A BEFORE INSERT trigger does not run on UPDATE, so an update could raise shares to 140% (problem 8). The runner tests both."),
        ("Which owner does Query 3 use if ownership changes mid-season?",
         "The owner on the first day of the season (assumption 17)."),
        ("Why does Q3 use COUNT(DISTINCT plot_id)?",
         "With co-owners the join can repeat a plot; DISTINCT makes sure two different plots are counted, not one plot twice."),
        ("Is renting from yourself counted in Q3?",
         "No: WHERE t.tenant_id <> w.person_id. That is not renting."),
        ("Change request: several tenants share one plot in a season.",
         "Tenancy becomes 'part of a plot': key (plot, season, tenant), new column area_m2_rented, and a rule that the rented areas do not exceed the plot area. Old rows get area = plot area."),
        ("Is the API Gateway enough for security?",
         "No. The gateway checks the role per route, but each service still checks its own business operations, and rows are filtered by the farmer's person_id in the repository."),
        ("Where are rent amounts hidden?",
         "Per field: field staff, other tenants and SMS messages never receive rent or shares; a farmer sees 'rent recorded', not the amount.")],
)

M["Sarah Mahmoud"] = dict(
    area="Seasons & Crops",
    pitch="I own the growing calendar: seasons, what was <b>planned</b> and what <b>actually</b> grew with its yield, and the rule that decides "
          "which plots exist in a season (view <code>v_plot_season</code>). That rule protects tenancy, plans and crops through six triggers.",
    tables=[("TABLE", "season", "One growing season, winter or summer of a given year. Season name and start date are each unique (seasons "
             "never overlap). <code>season_kind</code> is declared data, not derived: the calendar rule could change."),
            ("TABLE", "crop", "One kind of crop. A lookup table so that a crop name is spelled once."),
            ("TABLE", "crop_plan", "What was <b>intended</b> on one plot in one season. Key (plot_id, season_id): one crop per plot per season (assumption 10)."),
            ("TABLE", "actual_crop", "What really was sown, when, the harvest date and yield. Same key. <code>yield_kg</code> NULL = failed or not harvested; "
             "a CHECK refuses a harvest before sowing. It is a separate table from crop_plan (decision D8)."),
            ("VIEW", "v_plot_season", "A plot belongs to a season if it was registered on or before the season start and not closed on or before "
             "the season start. So a plot closed mid-season keeps the whole season; a new plot starts with the next one (assumption 9)."),
            ("TRIGGER", "trg_actual_plot_in_season", "With its five siblings (tenancy, crop_plan, actual_crop × insert/update): refuses a row "
             "for a plot that does not exist in that season, by looking it up in <code>v_plot_season</code>.")],
    queries=[("Q5", "Yield per crop: sum of kg ÷ sum of plot area, failed crops (NULL yield) excluded with WHERE."),
             ("Q6", "Plan versus reality: start from crop_plan and LEFT JOIN actual_crop. Rows where the crop differs, or where nothing was "
              "planted (the LEFT JOIN gives NULL) — C2 in Summer 2025 was left fallow."),
             ("Q11", "Every plot-season from v_plot_season with no actual crop: LEFT JOIN … WHERE a.plot_id IS NULL (anti-join).")],
    checks=[("C8", "Every actual crop is sown inside its own season — a sowing date outside it means a wrong season_id."),
            ("C9", "Every plot that exists in a season has a crop plan."),
            ("C12", "Rows left behind if a plot's dates are changed later (the triggers only watch the table being written).")],
    assumptions=[8, 9, 10, 11], decisions=["D8", "D9", "D12"], rels=["M3", "M4", "R9", "R10", "R11", "R12", "R13", "R14"],
    figs=[], problems=[2, 9, 17], drill=1, norm=("## 2. Normalization of raw form 1", "## 3. Normalization of raw form 2"),
    bonus=f"""
<h3>Your service: Agronomy</h3>
{tbl(["Responsibility", "Tables it owns", "Main operations"], [["Plans and records what grows, and decides which plots exist in a season.",
     "season, crop, crop_plan, actual_crop (+ the season_plot projection)", "open season · plan crop · record sowing and harvest · crops of a plot · plots existing in a season"]])}
<h3>Your pattern: Observer (publish and subscribe)</h3>
{fig(FIG / "Figure-3-Observer.png", "Figure 3: one PlotSplitRecorded event, five listeners.", "92%")}
<p><b>Problem in our story.</b> Recording a split has five consequences in five services: the heirs become owners, the current season must stay
on the old plot (assumption 9), future turns must stop, the history projection must grow, and people must be told.</p>
<p><b>Where.</b> The bus and the interface <code>LandEventListener</code>, implemented by <code>TenureListener</code>, <code>SeasonGuard</code>
(yours, in Agronomy), <code>TurnScheduler</code>, <code>HistoryProjection</code> and <code>NotifyListener</code>. Land Registry knows none of them,
so a new listener needs no change in the split code. The rejected alternative — Land Registry calling each service in turn — would make a split
fail whenever the SMS provider is down.</p>
<h3>Your extra part: the events on the bus, and the season_plot projection</h3>
{tbl(["Event", "Published by", "Subscribed by", "Carries"], [
    ["PlotSplitRecorded, PlotMergedRecorded", "Land Registry", "Tenure, Agronomy, Water & Soil, Land History, Notifier", "event, date, parents, children, area per link"],
    ["PlotRegistered", "Land Registry", "Agronomy, Water & Soil", "plot code, area, registration date"],
    ["OwnershipChanged", "Tenure", "Land History, Notifier", "plot, person, share, from-date"],
    ["CropHarvested, SeasonOpened", "Agronomy", "Land History", "plot, season, crop, yield; season dates"],
    ["InputApplied, RecallIssued", "Inputs & Recall", "Land History, Notifier", "lot, plot, quantity, date; affected plots"],
    ["TurnScheduled, SoilSampled", "Water & Soil", "Land History, Notifier", "canal, week, day, plot, hours; sample result"]])}
<p><b>Events carry facts, not commands:</b> "a split happened", and each service decides what it means for its own tables.</p>
<p><b>§3.2 season_plot.</b> <code>v_plot_season</code> was the one place where the old model joined two areas: plot dates (Land Registry) and season
dates (Agronomy). In the services it becomes a table <code>season_plot(season_id, plot_id)</code> owned by Agronomy, built from
<code>PlotRegistered</code>, <code>PlotSplitRecorded</code>, <code>PlotMergedRecorded</code> and <code>SeasonOpened</code>, rebuilt nightly, with check C12 as the arbiter.</p>
""",
    qa=[("Why are crop plan and actual crop two tables?",
         "They are different facts. A plan can exist with no actual crop (fallow), the actual crop can differ (Q6), and in one table the actual columns would all be NULL together (D8)."),
        ("Why is the key of actual_crop (plot_id, season_id) and not including crop_id?",
         "Assumption 10: one crop per plot per season. Putting the crop in the key would allow two (D9). That is exactly the likely change request."),
        ("Explain v_plot_season with B1, B2 and B12.",
         "B1 and B2 closed and B12 registered on 1 May 2025, the first day of Summer 2025. closed_on > season start is false for B1/B2, registered_on ≤ start is true for B12, so only B12 is in Summer 2025 — never both (problem 2)."),
        ("Why a view and not a stored plot × season table?",
         "It is derivable from the plot and season dates; a stored table would need to be maintained and could disagree (D12)."),
        ("Is season_kind a transitive dependency?",
         "start_date is itself a candidate key (seasons don't overlap). A dependency on a candidate key does not break 3NF; and we keep it as declared data."),
        ("What does LEFT JOIN … IS NULL do in Q11?",
         "It keeps the plot-seasons that have no matching actual crop: an anti-join. An inner join would hide them."),
        ("Why was check C8 changed?",
         "It used to skip plot C2 by name. A check must hold for every row; fallow land is a normal case reported by Q6/Q11, not an error (problem 17)."),
        ("A1a was harvested after it was closed. Is that a bug?",
         "No. Assumption 9: the season in progress stays on the old plot, including its harvest."),
        ("Walk us through normalizing the season sheet.",
         "Tidy up (remove the total yield, move owner names out, invent ids) → 1NF removes the two nested repeating groups → 2NF moves plot and lot facts to PLOT and INPUT LOT → 3NF moves tenant name/phone to PERSON and product kind to INPUT PRODUCT → design choice: split PLOT SEASON into tenancy, plan and actual."),
        ("Change request: two crops on one plot in one season.",
         "Key of crop_plan and actual_crop becomes (plot, season, crop), add area_share_pct with total ≤ 100, recreate the in-season triggers, rewrite Q1, Q5, Q6, Q11, C9; old rows get 100%."),
        ("What is the Observer pattern here?",
         "Land Registry publishes PlotSplitRecorded; five listeners react on their own. Adding a listener changes nothing in the publisher, and a slow listener never blocks the split."),
        ("What replaces v_plot_season across services?",
         "Agronomy's season_plot projection, fed by plot and season events, rebuilt nightly and checked by C12.")],
)

M["Mariam Mohamed"] = dict(
    area="Inputs, Recall & Sample Data",
    pitch="I own traceability: fertilizer product → lot → application on a plot, so a bad lot can be traced to every <b>current</b> plot that "
          "contains treated land even after splits and merges (Q7). I also own the full-history view (Q13) and the sample data with its awkward cases.",
    tables=[("TABLE", "input_product", "One kind of fertilizer, compost or pesticide. <code>product_kind</code> is limited by a CHECK to three values."),
            ("TABLE", "input_lot", "One delivery batch of a product from a supplier, received on a date. A recall names a <b>lot</b>, not a product. "
             "The supplier is kept as text (assumption 12)."),
            ("TABLE", "input_application", "One spreading of one lot on one plot on one date. Key (plot, lot, applied_on): the same lot can be "
             "spread on the same plot on different days. The season is not stored: it follows from the date (D13)."),
            ("VIEW", "v_land_history", "Everything that ever happened on the land of a plot: joins <code>v_plot_ancestry</code> to a UNION ALL of "
             "owners, tenants, crops, inputs, irrigation (the ISO week turned back into a date) and soil samples.")],
    queries=[("Q7", "Recall. <code>treated</code> = plots that received lot LOT-S3-1. <code>back</code> walks from every current plot to its ancestors, "
              "multiplying area weights, and <b>stops</b> at a treated plot (all its land was treated). Summing the weights × area gives the affected m²: "
              "AC is 11,000 m² but only the 6,000 m² that came from C1 were treated."),
             ("Q13", "One SELECT on v_land_history for A1b1: 30 rows from 2023 on A1 to 2026 on A1b1 — the 'full history of the exact piece of land' the story asks for.")],
    checks=[("C10", "An input is not applied before its lot was received.")],
    assumptions=[12], decisions=["D11", "D13", "D15"], rels=["M5", "R15", "R16", "R17"],
    figs=[], problems=[5, 7, 10], drill=6,
    extra=f"""
<h3>The sample data and its awkward cases</h3>
<p><code>sql/02_load_data.sql</code> is plain INSERT statements (the real deliverable). It is written by <code>scripts/gen_load_data.py</code> so that
250+ rows are not typed by hand. The generator also <b>asserts</b> that every plot-season agrees with the rule of v_plot_season.</p>
{tbl(["Table", "Rows"], [[k, v] for k, v in re.findall(r"'(\w+)': (\d+)", re.search(r"Row counts after loading: (\{.*\})", read("outputs/query_results.txt")).group(1))])}
<ul><li>A plot split, then split again (A1 → A1b → A1b1, A1b2) and a split in three (E1).</li>
<li>A merge in the middle of a season (A1a + C1 → AC) and a merge by a buyer (B1 + B2 → B12).</li>
<li>A split and later re-joined plot (F1 → F1a, F1b → F1m: the diamond).</li>
<li>A mixed event: G1 and G2 re-divided into M1 and M2.</li>
<li>Co-owners (A1b2), a person who is owner and tenant (Samir Adel), a person with no national id, one with no phone.</li>
<li>A fallow plot (C2, Summer 2025), plans that differ from reality, a plot on two canals in one week, a canal with no turns, soil samples taken before a split.</li></ul>
""",
    bonus=f"""
<h3>Your service: Inputs &amp; Recall</h3>
{tbl(["Responsibility", "Tables it owns", "Main operations"], [["Traces every input from supplier to the exact piece of land that received it.",
     "input_product, input_lot, input_application", "register product · receive lot · record application · trace lot to current plots · issue recall"]])}
<p>Publishes <code>InputApplied</code> and <code>RecallIssued</code>. Calls Land Registry synchronously (<code>GET /plots/{{id}}/status</code>) because an
application on a closed plot is refused at the door.</p>
<h3>Your pattern: Repository (object-oriented)</h3>
{fig(FIG / "Figure-5-Repository.png", "Figure 5: the recursive lineage query behind one interface.", "92%")}
<p><b>Problem in our story.</b> Query 1 (and your Q7) is a recursive query with two weights per path, and the same ancestor can be reached twice
(the diamond, Q1c).</p>
<p><b>Where.</b> Land History and Land Registry use the interfaces <code>PlotRepository</code> and <code>LineageRepository</code>, with SQLite
implementations. The recursion, the <code>SUM(weight)</code> and the <code>GROUP BY plot_id</code> that fixes the diamond live in one class:
services never write SQL, and a fix lives in one place. Changing the database later means a new implementation, not new services.</p>
<h3>Your extra part: synchronous calls and the outbox</h3>
<p>Rule: a call is synchronous when the answer is needed <b>before</b> the user's change can be saved; everything else is an event.</p>
{tbl(["Caller → callee", "Carries", "Why synchronous"], [
    ["API Gateway → Identity Provider", "the token: who is calling, which role", "nothing is routed before the token is valid"],
    ["API Gateway → any service", "the routed REST call", "the client is waiting"],
    ["Tenure → Agronomy", "GET /seasons/{id}", "a tenancy needs a season that exists"],
    ["Inputs & Recall → Land Registry", "GET /plots/{id}/status", "an application on a closed plot is refused"],
    ["Water & Soil → Land Registry", "GET /plots?ids=", "a turn needs a plot that exists that week"],
    ["Registry, Tenure, Water & Soil → external", "deeds, maps, invoices, reminders", "the user's own action, they need the result now"]])}
<p><b>Outbox:</b> the event is written into an outbox table in the <b>same transaction</b> as the business rows; a relay publishes it after the
commit. So "saved but never announced" cannot happen, even when the bus is down.</p>
""",
    qa=[("Why three tables (product, lot, application) and not the product name on the application?",
         "The lot is what a recall needs, and product name and kind depend on the product, not on the application. Repeating them would break 3NF (D11)."),
        ("Why is applied_on part of the key of input_application?",
         "The same lot can be spread on the same plot on two different days; without the date the second spreading would break the key."),
        ("Why is the season not stored on an application?",
         "It is derivable from the date (D13); a stored copy could disagree."),
        ("Explain Q7 step by step.",
         "Find treated plots; from every current plot walk up the lineage multiplying area weights; stop when a treated plot is reached; sum weight × area per current plot."),
        ("Why does Q7 stop at a treated plot?",
         "All its land was treated, so its own ancestors add nothing; going further would count the same land twice."),
        ("Why does AC show 6,000 affected m² and not 11,000?",
         "Only the land that came from C1 (6,000 m²) was treated; the 5,000 m² from A1a were not (problem 13 is the same idea)."),
        ("What does v_land_history do with irrigation weeks?",
         "It turns (iso_year, iso_week, turn_day) back into a date: Monday of ISO week 1 is found from 4 January, then (week-1)·7 + day-1 days are added."),
        ("Why generate the INSERTs with a script?",
         "To avoid typing 250+ rows by hand and making copy errors. The SQL file is still plain INSERTs that anyone can read."),
        ("What did problem 7 teach us?",
         "A check that can never fail looks like a check that passes. Every check must be seen failing on bad data — the runner now has self-tests."),
        ("Change request: a tenant may sub-let.",
         "New SUBLEASE entity: key (plot_id, season_id), composite FK to tenancy, subtenant_id FK to person, a rule that the sub-tenant is not the tenant. No existing row changes."),
        ("What is the Repository pattern for?",
         "To hide the SQL (here the recursive lineage query) behind an interface, so services call findAncestors() and the fix lives in one class."),
        ("When is a call synchronous and when an event?",
         "Synchronous only if the answer is needed before saving the user's change; everything else is an event.")],
)

M["Radwa Yousry"] = dict(
    area="Water & Soil",
    pitch="I own the water and the soil: canals, the weekly turn schedule (one canal gives one plot water on one day of an ISO week) and soil "
          "samples. I answer required Query 2, and Q9 shows that soil samples taken before a split still belong to the history of today's plot.",
    tables=[("TABLE", "canal", "One irrigation canal, unique name, maximum flow in litres per second."),
            ("TABLE", "irrigation_turn", "One day of water from one canal to one plot in one week. Key (canal_id, iso_year, iso_week, turn_day): "
             "a canal serves <b>one plot per day</b>, but a plot may get turns from two canals in the same week (A3). Week 53 is accepted only in "
             "years that have one (1 Jan or 31 Dec is a Thursday)."),
            ("TABLE", "soil_sample", "One soil test of one plot on one date: pH (0–14), salinity (dS/m), organic matter (%). Old samples stay on the "
             "old plot; today's plot reaches them through the lineage (assumption 14).")],
    queries=[("Q2a", "Plain equality on canal name, ISO year and ISO week: Nasr Canal in 2026-W21 serves A1b1, A1b2, AC and A3."),
             ("Q2b", "Salam Canal, same week: B12 and A3 — A3 is served by two canals that week."),
             ("Q2c", "Tawfiqia Branch has no turns that week: the right answer is zero rows."),
             ("Q8", "Current plots whose <b>latest</b> sample (correlated subquery with MAX) has pH > 8 or salinity > 3: A1b1."),
             ("Q9", "Recursive ancestry of A1b1, joined to soil_sample: four samples, two on A1, one on A1b, one on A1b1."),
             ("Q10", "GROUP BY plot and week, HAVING more than one distinct canal: A3 in 2026-W21."),
             ("Q14", "NOT EXISTS: canals with no turn at all (Mahmoudiya Feeder).")],
    checks=[("C11", "A plot is only irrigated, sampled or treated while it exists (between registered_on and closed_on). The irrigation part "
                    "turns the ISO week into its Monday first.")],
    assumptions=[13, 14], decisions=["D10"], rels=["M6", "R18", "R19", "R20"],
    figs=[], problems=[3, 14], drill=4, norm=("## 3. Normalization of raw form 2", "## 4. Why we normalized"),
    bonus=f"""
<h3>Your service: Water &amp; Soil</h3>
{tbl(["Responsibility", "Tables it owns", "Main operations"], [["Schedules the shared canals and keeps the soil record of each plot.",
     "canal, irrigation_turn, soil_sample", "define canal · schedule weekly turn · record sample · plots served by a canal in a week"]])}
<p>Calls Land Registry (<code>GET /plots?ids=</code>) before scheduling; listens to <code>PlotSplitRecorded</code> to stop the closed plot's
future turns; publishes <code>TurnScheduled</code> and <code>SoilSampled</code>.</p>
<h3>Your pattern: Database per Service (architectural)</h3>
<p><b>Problem in our story.</b> The land registry must stay the single writer of plot lineage, while the agronomy calendar and the water schedule change
much more often and for different reasons.</p>
<p><b>Where.</b> The six datastores of Figure 1. Each service owns its tables and no other service writes them; a boundary change is a fact Land Registry
<b>publishes</b>, not a row another service edits. Our core design is the rejected alternative (one schema with views): fine for a course project,
wrong for a cooperative with thousands of plots, different write rates, backups and people responsible. The cost: cross-area rules (C5, C12) become
events plus nightly checks.</p>
<h3>Your extra part: the architecture diagram</h3>
{fig(FIG / "Figure-1-System-architecture.png", "Figure 1: clients, gateway, six services, their datastores, the bus, the cache and external systems.")}
<ul><li><b>Clients:</b> office web app, field mobile app, admin console.</li>
<li><b>Edge:</b> the API Gateway (sign-in, roles, rate limit, audit) and a <b>read cache</b> for plot and season lookups — never the source of truth.</li>
<li><b>Services:</b> Land Registry, Tenure, Agronomy, Inputs &amp; Recall, Water &amp; Soil, Land History — each with its own database.</li>
<li><b>Event bus:</b> carries facts (PlotSplitRecorded …), not commands.</li>
<li><b>External systems:</b> identity provider (sign-in), payment (rent), SMS and e-mail (turn and season notices), maps (plot boundaries), object storage (deeds, lab reports).</li>
<li><b>Arrows:</b> solid = synchronous REST call; dashed = event on the bus; dotted = call to an external system. Every arrow is labelled with what it carries.</li></ul>
""",
    qa=[("Why store iso_year and iso_week and not a date?",
         "SQLite has no portable ISO-week function; two integers make Query 2 a plain equality (D10). The week number alone repeats every year, so the year is needed."),
        ("What does the key of irrigation_turn guarantee?",
         "One canal gives water to one plot per day. It does not stop a plot from being on two canals (A3, Q10)."),
        ("Why is the key not (canal, year, week, plot)?",
         "The same canal can give the same plot two days in one week; that key would forbid it."),
        ("How does the database refuse week 53 of 2025?",
         "A CHECK: week 53 only if 1 January or 31 December of that year is a Thursday (problem 14)."),
        ("A soil sample was taken on A1 before it was split. Where is it for A1b1?",
         "It stays on A1. Q9 walks the lineage from A1b1 back to A1 and lists it (assumption 14)."),
        ("Why does Q2c return no rows, and is that right?",
         "Tawfiqia Branch has no turns in that week; 'no plots' is the correct answer. We do not need a 'sheet' table for empty weeks (normalization form 2)."),
        ("How is the Monday of an ISO week calculated?",
         "Week 1 contains 4 January. Go back (weekday of 4 Jan + 6) % 7 days to its Monday, then add (week-1)·7 days (problem 3)."),
        ("Why was Owner Name removed from the canal sheet?",
         "It is a fact about the plot at a date, possibly several owners; it lives in ownership."),
        ("What does check C11 test?",
         "That irrigation, soil samples and applications happen only while the plot exists. The runner proves it fails on three bad rows."),
        ("Change request: a canal gives two plots water at the same time on one day.",
         "Add plot_id to the key of irrigation_turn and check that the hours of one canal-day add up to at most 24. Q2 and Q10 do not change."),
        ("Why Database per Service and not one shared database?",
         "Different write rates, backups and owners; the registry must be the only writer of lineage; the water schedule can be rebuilt without touching land history."),
        ("What is the cache for, and what is it not?",
         "Repeated read-only lookups (plot code → area, season dates). It is never the source of truth.")],
)

M["Mohamed Salah"] = dict(
    area="Model Integrity & Testing",
    pitch="I own how the pieces fit together and how we prove they work: the E-R diagrams, the relationship sentences, the logical model and its "
          "functional dependencies (3NF), the date CHECKs, and the test runner that rebuilds everything and prints ALL GOOD.",
    tables=[], queries=[], checks=[],
    assumptions=[], decisions=["D14", "D15"], rels=["M1", "M2", "M3", "M4", "M5", "M6", "M7"],
    figs=[(IMG / "er-conceptual.png", "Conceptual E-R diagram: entity classes and the many-to-many relationships of the story."),
          (IMG / "er-resolved.png", "Resolved E-R diagram: each many-to-many replaced by an intersection entity.")],
    problems=[1, 15, 16], drill="method",
    extra=f"""
<h3>Reading the diagrams (crow's foot, as in the course)</h3>
{tbl(["Line end", "Meaning", "Course sentence"], [["<code>||</code>", "exactly one", "must ... one and only one"],
    ["<code>|o</code>", "zero or one", "may ... one"], ["<code>}|</code>", "one or more", "must ... one or more"],
    ["<code>}o</code>", "zero or more", "may ... one or more"]])}
<p>Read each line from the first entity: <code>PLOT ||--|{{ OWNERSHIP</code> = each PLOT must be owned through one or more OWNERSHIPs;
each OWNERSHIP must be of one and only one PLOT.</p>
<h3>The logical model and its functional dependencies</h3>
{md(section(NORM, "### Functional dependencies of the final tables", "## 2. Normalization"))}
<p><b>3NF in one sentence:</b> every left side above is a candidate key, so no non-key column depends on part of a key (2NF) or on another non-key column (3NF).</p>
<h3>The date CHECK on every date column</h3>
{sql("CHECK (d GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'\n       AND d = COALESCE(date(julianday(d)), ''))")}
<p>The GLOB forces the YYYY-MM-DD shape. <code>julianday('2026-02-30')</code> rolls over to 2 March, so the round trip gives a different string
and the row is rejected. The older <code>d = date(d)</code> accepted 30 February on some SQLite versions.</p>
<h3>Derivable columns: removed, or kept on purpose</h3>
{md(section(SOL, "| Derivable fact | Decision |", "### Points that look odd"))}
<h3>The test runner, step by step</h3>
<ol><li>Deletes and rebuilds <code>build/farm.db</code> from the DDL and the load script, with <code>PRAGMA foreign_keys = ON</code> on every connection.</li>
<li>Runs the 12 checks; each must return zero rows (<code>outputs/checks.txt</code>).</li>
<li>Runs the 19 query blocks and saves them (<code>outputs/query_results.txt</code>), then compares them with the expected answers stored in the script (<code>expected_vs_actual.txt</code>).</li>
<li>31 constraint tests: each bad statement must be rejected <b>with the expected error</b> (FOREIGN KEY, UNIQUE, CHECK or the trigger's message); legal statements must be accepted. Each runs inside a SAVEPOINT and is rolled back.</li>
<li>Self-tests that prove the checks can fail: C8, C11, C12 and the diamond for Query 1.</li>
<li>Prints <b>ALL GOOD</b> or the list of failures, and writes <code>run_log.txt</code>.</li></ol>
""",
    bonus=f"""
<h3>Your service: Land History</h3>
{tbl(["Responsibility", "Tables it owns", "Main operations"], [["Answers the history questions of the story from a read model it keeps, and owns no source table.",
     "none (read model land_crop_history; v_plot_ancestry and v_land_history become stored projections)", "crop history of the land now in plot P · full dossier of a plot · rebuild the projection"]])}
<h3>Your pattern: State (object-oriented)</h3>
{fig(FIG / "Figure-4-State.png", "Figure 4: Registered, active, closed. Once closed, a plot accepts no write.", "92%")}
<p><b>Problem in our story.</b> Decision D1: a plot is never edited when its boundary changes. The database enforces this with dates; the service must
also refuse the operation in a way that explains itself.</p>
<p><b>Where.</b> Land Registry, class <code>Plot</code> with <code>PlotState</code>, <code>RegisteredState</code>, <code>ActiveState</code>, <code>ClosedState</code>.
<code>ClosedState</code> raises <code>ClosedPlotIsHistory</code> for <code>close()</code> and <code>split()</code> — the same rule as check C4, placed where the
programmer meets it. A fourth state later = one class, not a flag checked in every operation.</p>
<h3>Your extra part 1: every table has exactly one owner service</h3>
{tbl(["Service", "Tables it owns"], [["Land Registry", "plot, land_event, plot_lineage"], ["Tenure", "person, ownership, tenancy"],
    ["Agronomy", "season, crop, crop_plan, actual_crop (+ v_plot_season as season_plot)"], ["Inputs & Recall", "input_product, input_lot, input_application"],
    ["Water & Soil", "canal, irrigation_turn, soil_sample"], ["Land History", "no source table; v_plot_ancestry and v_land_history as a read model"]])}
<p>Services follow <b>business areas</b>, not tables: the five areas change for different reasons. A table is written only by its owner.</p>
<h3>Your extra part 2: Query 1 across two services</h3>
<p>In the core, Query 1 joins <code>plot_lineage</code> (Land Registry) with <code>actual_crop</code> (Agronomy). Across services it is not a join any more.</p>
<ul><li><b>Decision: Land History keeps a copy.</b> On <code>PlotSplitRecorded</code> it extends <code>land_crop_history</code> with a row for each new child
for every ancestor it knew, with both shares; <code>CropHarvested</code> adds the yield. Query 1 becomes one local SELECT.</li>
<li><b>Why a copy:</b> it is read on every advisory visit, while splits happen a few times a year; it keeps working when the registry is down.</li>
<li><b>The lag:</b> every reply carries <code>as_of</code>; <code>?fresh=true</code> calls Land Registry and Agronomy directly (the audit screen always does);
a nightly reconciliation recomputes and <b>alerts</b> on a difference instead of silently repairing it.</li>
<li><b>Rejected:</b> calling both services on every read — a recursive query and two network hops on the busiest screen.</li></ul>
""",
    qa=[("Read this line of the diagram: PLOT ||--|{ OWNERSHIP.",
         "Each PLOT must be owned through one or more OWNERSHIPs; each OWNERSHIP must be of one and only one PLOT."),
        ("What is an intersection entity?",
         "The entity that resolves a many-to-many relationship and carries its own facts (dates, shares, rent). We have seven."),
        ("Define 1NF, 2NF and 3NF in one line each.",
         "1NF: no repeating groups, one value per cell. 2NF: no non-key column depends on part of a composite key. 3NF: no non-key column depends on another non-key column."),
        ("Is plot_code depending on plot_id a problem for 3NF?",
         "No. plot_code is a candidate key (unique); dependencies on candidate keys are allowed."),
        ("Child area_m2 is derivable from lineage. Is that redundancy?",
         "Yes, kept on purpose: plots without lineage need an area. It is between tables, so not a 3NF issue, and check C2 catches disagreement."),
        ("Why SQLite and not PostgreSQL?",
         "Nothing to install, it runs everywhere with Python. The cost: no exclusion constraints, so overlaps need triggers (D14, problem 4)."),
        ("Why must PRAGMA foreign_keys be turned on?",
         "SQLite has foreign keys off by default, per connection. Without it a row can point to nothing and the tests pass for the wrong reason (problem 5)."),
        ("How do you know a constraint test passed for the right reason?",
         "Each test names the error it expects (FOREIGN KEY, UNIQUE, CHECK or the trigger text); rejection for another reason is a FAIL (problem 11)."),
        ("Why does the runner also test legal data?",
         "A rule that rejects everything would pass every 'must reject' test. Legal data must be accepted (problem 12)."),
        ("What did problem 16 teach us?",
         "A change that must apply everywhere was missed on two season columns; search every form of the old code and add a test per table."),
        ("What is the State pattern here?",
         "The plot's behaviour depends on its state; a closed plot refuses close() and split() with ClosedPlotIsHistory, so D1 is enforced in one place."),
        ("Why does Land History keep a copy instead of calling the two services?",
         "Reads are frequent and splits rare; a copy gives one indexed query and works when the registry is down. Freshness is shown with as_of and checked nightly.")],
)


# ------------------------------------------------------------------ build one guide
CSS = """
@page { size: A4; margin: 16mm 15mm 16mm 15mm; }
* { box-sizing: border-box; }
body { font-family: 'Inter','Segoe UI','Helvetica Neue',Arial,sans-serif; color:#1f2a24; font-size:10.2pt; line-height:1.5; }
h1 { font-size:20pt; color:#1e4d36; margin:0 0 6pt; }
h1.part { page-break-before: always; border-bottom:3px solid #c9a227; padding-bottom:4pt; }
h2 { font-size:14pt; color:#1e4d36; margin:16pt 0 6pt; border-left:5px solid #3f8f5f; padding-left:8pt; page-break-after:avoid; }
h3 { font-size:12pt; color:#2d6b4a; margin:13pt 0 5pt; page-break-after:avoid; }
h4,h5,h6 { font-size:10.5pt; color:#2d6b4a; margin:10pt 0 4pt; page-break-after:avoid; }
p { margin:4pt 0 6pt; } ul,ol { margin:4pt 0 6pt 16pt; padding:0; } li { margin:2pt 0; }
code { font-family:'JetBrains Mono','DejaVu Sans Mono',monospace; font-size:8.8pt; background:#eef4ef; padding:0 2pt; border-radius:2pt; }
pre { font-family:'JetBrains Mono','DejaVu Sans Mono',monospace; font-size:7.8pt; line-height:1.35; background:#f5f7f4; border:1px solid #d9e3db;
      border-radius:4pt; padding:6pt 8pt; white-space:pre-wrap; word-break:break-word; page-break-inside:avoid; }
pre.sql { background:#f3f6fb; border-color:#d3dcec; } pre.out { background:#fbfaf3; border-color:#e9e1c0; }
table { border-collapse:collapse; width:100%; margin:5pt 0 9pt; font-size:8.9pt; page-break-inside:auto; }
tr { page-break-inside:avoid; }
th { background:#1e4d36; color:#fff; text-align:left; padding:4pt 5pt; font-weight:600; }
td { border-bottom:1px solid #dfe6e0; padding:3.5pt 5pt; vertical-align:top; } tr:nth-child(even) td { background:#f7faf7; }
figure { margin:8pt 0; text-align:center; page-break-inside:avoid; } img { max-width:100%; max-height:200mm; }
figcaption { font-size:8.5pt; color:#5b6b61; margin-top:3pt; font-style:italic; }
.box { border-radius:5pt; padding:7pt 10pt; margin:8pt 0; page-break-inside:avoid; border:1px solid #cfe0d3; background:#f2f8f3; }
.box.key { background:#fff8e1; border-color:#e8d48a; } .box.warn { background:#fdf0ee; border-color:#efc4bb; }
.box-t { font-weight:700; color:#1e4d36; margin-bottom:3pt; }
.lead { font-size:10.8pt; color:#3a4a40; }
.item { border:1px solid #dfe6e0; border-radius:5pt; padding:6pt 9pt; margin:7pt 0; page-break-inside:avoid; }
.item .tag { display:inline-block; font-size:7.5pt; font-weight:700; letter-spacing:.06em; color:#fff; background:#3f8f5f; border-radius:3pt; padding:1pt 5pt; margin-right:5pt; }
.qa { margin:6pt 0; page-break-inside:avoid; } .qa .q { font-weight:700; color:#1e4d36; } .qa .a { margin-left:12pt; }
.cover { height:262mm; display:flex; flex-direction:column; justify-content:space-between; padding:6mm 4mm; page-break-after:always;
         background:linear-gradient(160deg,#1e4d36 0%,#2d6b4a 55%,#3f8f5f 100%); color:#fff; border-radius:6pt; }
.cover .top { font-size:9pt; letter-spacing:.18em; text-transform:uppercase; opacity:.85; padding:8mm 8mm 0; }
.cover .mid { padding:0 8mm; } .cover .title { font-size:34pt; font-weight:800; line-height:1.05; }
.cover .sub { font-size:13pt; margin-top:6pt; opacity:.9; } .cover .name { font-size:22pt; font-weight:700; margin-top:22mm; color:#f3d36b; }
.cover .role { font-size:12pt; margin-top:3pt; }
.cover .bot { padding:0 8mm 8mm; font-size:9pt; opacity:.85; }
.cover table { color:#1f2a24; } .cover td { background:#ffffffe8 !important; } .cover th { background:#c9a227; color:#1f2a24; }
.toc li { margin:3pt 0; } li.chk { list-style:none; margin-left:-12pt; padding:2pt 0; border-bottom:1px dotted #cfd8d1; }
div.out table { font-size:7.6pt; margin-bottom:2pt; } div.out th { background:#7a6a1f; } .cnt { font-size:7.6pt; color:#6b6b5b; margin-bottom:8pt; }
"""


def item(tag, title, body):
    return f'<div class="item"><span class="tag">{tag}</span><b>{title}</b>{body}</div>'


def guide(name):
    m = M[name]
    role = next(t for t in TEAM if t[0] == name)
    share = [["Core area", m["area"]], ["Required query", role[2]], ["Bonus", role[3]],
             ["Problems log entries", ", ".join(map(str, m["problems"]))],
             ["Change request", "the 7-step method + example 3" if m["drill"] == "method" else f"example {m['drill']}"]]
    h = [f"""<div class="cover"><div class="top">Information Modelling · Team project · Idea 7</div>
<div class="mid"><div class="title">The Plot<br/>That Split</div><div class="sub">Farm land and crop history — personal study guide for the discussion</div>
<div class="name">{name}</div><div class="role">{m['area']}</div></div>
<div class="bot">{tbl(["Your share", ""], share)}<p>Every member has the same kind of share; there is no team leader. Study your part until you can explain it alone,
and Part A until you can explain the whole model.</p></div></div>"""]
    h.append(f"""<h1>Contents</h1><ol class="toc"><li>Part A — The whole model in short (same in every guide)</li>
<li>Part B — Your part of the core model: {m['area']}</li><li>Part C — Your part of the bonus</li>
<li>Part D — Problems-log entries you present</li><li>Part E — Your change-request example</li>
<li>Part F — Discussion questions and answers</li><li>Part G — One-page checklist</li></ol>
{box("Your 30-second pitch (say this first if asked 'what was your part?')", f"<p>{m['pitch']}</p>", "key")}""")
    h.append(common())

    # Part B
    h.append(f'<h1 class="part">Part B — Your part of the core model: {m["area"]}</h1>')
    if m["tables"]:
        h.append("<h2>Tables, views and triggers</h2>")
        for kind, nm, note in m["tables"]:
            h.append(item(kind, nm, f"<p>{note}</p>" + sql(ddl_block(kind, nm))))
    for p, cap in m["figs"]:
        h.append(fig(p, cap))
    if m["rels"]:
        h.append("<h2>Relationships as two sentences</h2>")
        rows = []
        for r in m["rels"]:
            c = table_row(r)
            rows.append([r, c[1], c[2], c[0]] if r.startswith("R") else [r, c[0], c[1], "resolved by " + c[2]])
        h.append(tbl(["#", "Sentence 1", "Sentence 2", "Between / resolved by"], rows, raw=False))
    if m["assumptions"]:
        h.append("<h2>Client questions and the assumptions we made</h2>")
        h.append(tbl(["#", "Question to the client", "Our assumption"], [[str(n)] + table_row(str(n)) for n in m["assumptions"]], raw=False))
    if m["decisions"]:
        h.append("<h2>Design decisions and the alternatives we rejected</h2>")
        h.append(tbl(["#", "Decision", "Rejected alternative", "Why"], [[d] + table_row(d) for d in m["decisions"]], raw=False))
    if m["queries"]:
        h.append("<h2>Your queries: the SQL, how it works, the result</h2>")
        for q, note in m["queries"]:
            title, body = QUERIES[q]
            h.append(item(q, esc(title), f"<p>{note}</p>" + sql(body) + "<p><b>Result on our sample data:</b></p>" + result(q)))
    if m["checks"]:
        h.append("<h2>Your data-quality checks (each must return zero rows)</h2>")
        for c, note in m["checks"]:
            title, body = CHECKS[c]
            h.append(item(c, esc(title), f"<p>{note}</p>" + sql(body)))
    if m.get("norm"):
        h.append("<h2>Your normalization example</h2>" + md(section(NORM, *m["norm"]), shift=0))
    if m.get("extra"):
        h.append(m["extra"])

    h.append('<h1 class="part">Part C — Your part of the bonus (system design)</h1>')
    h.append("<p>The bonus document is <code>docs/system-design/Idea7_System_Design.pdf</code>. Any member may be asked about any service or pattern, "
             "but these are the ones you explain first. Every service and pattern must be tied to <b>our story</b> and <b>our tables</b>.</p>")
    h.append(m["bonus"])

    h.append('<h1 class="part">Part D — Problems-log entries you present</h1>')
    h.append("<p>Be ready to tell each one as: what went wrong → why → how it was fixed → what we learned.</p>")
    for n in m["problems"]:
        h.append(f'<div class="item">{md(problem(n), shift=1)}</div>')

    h.append('<h1 class="part">Part E — Your change-request example</h1>')
    if m["drill"] == "method":
        h.append(md(section(DRILL, "## The method", "## Worked example 1:"), shift=0) + md(drill(3), shift=0))
    else:
        h.append(md(drill(m["drill"]), shift=0))
    h.append(box("If the instructor's rule is a different one", "<p>Use the same 7 steps (Part A, §6). Start with the assumption it breaks, then entity "
                 "classes, relationships, tables, queries/checks, data — and only then the SQL. Say clearly what does <b>not</b> change.</p>"))

    h.append('<h1 class="part">Part F — Discussion questions and answers</h1>')
    h.append("<p>Cover the answer, say yours out loud, then compare.</p>")
    for i, (q, a) in enumerate(m["qa"], 1):
        h.append(f'<div class="qa"><div class="q">{i}. {esc(q)}</div><div class="a">{esc(a)}</div></div>')
    h.append("<h2>Questions about the whole model (anyone can be asked)</h2>")
    for i, (q, a) in enumerate(GENERAL_QA, len(m["qa"]) + 1):
        h.append(f'<div class="qa"><div class="q">{i}. {esc(q)}</div><div class="a">{esc(a)}</div></div>')

    h.append('<h1 class="part">Part G — One-page checklist</h1><p>Tick each line when you can do it without notes.</p><ul>')
    for line in CHECKLIST(m):
        h.append(f'<li class="chk">☐ {line}</li>')
    h.append("</ul>")
    return f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>{name} — study guide</title><style>{CSS}</style></head><body>{"".join(h)}</body></html>'


GENERAL_QA = [
    ("Tell us the story of idea 7 in 30 seconds.",
     "A cooperative's plots are split, merged, rented per season, planted, irrigated and tested; it needs the full history of the exact piece of land even after its boundaries changed. We close old plots and link new ones through plot_lineage."),
    ("How many tables, and which are intersection entities?",
     "Sixteen. Intersection entities: ownership, tenancy, crop_plan, actual_crop, input_application, irrigation_turn, plot_lineage."),
    ("Which rules are not enforced by keys or CHECKs?",
     "Overlaps and shares (triggers), plot-exists-in-season (triggers), areas add up and shares total exactly 100 (checks C1, C2, C6)."),
    ("How do you prove the queries are correct?",
     "The runner compares every result with expected answers stored in the script, and the saved outputs are in outputs/. It ends with ALL GOOD."),
    ("Which parts did an AI tool help with, and do you understand them?",
     "The first draft was produced with an AI assistant and is cited in docs/05. Every member reviewed it, and we can explain every table, query and decision — that is what this guide is for."),
]


def CHECKLIST(m):
    lines = ["Tell the story and the design idea (D1) in 30 seconds.",
             "Draw the logical E-R diagram of your area on the board with PK/FK and crow's feet.",
             "Read any relationship line as two must/may sentences."]
    lines += [f"Write the CREATE TABLE of <code>{nm}</code> from memory and explain its key." for k, nm, _ in m["tables"] if k == "TABLE"]
    lines += [f"Explain {q} line by line and say its result." for q, _ in m["queries"]]
    lines += [f"Explain check {c} and give data that would make it fail." for c, _ in m["checks"]]
    lines += ["Give your assumptions and decisions with the rejected alternative.",
              "Explain your bonus service, its tables and operations, and your design pattern with its class diagram.",
              f"Tell your problems-log entries ({', '.join(map(str, m['problems']))}).",
              "Answer a change request with the 7 steps before touching the DDL.",
              "Run python3 scripts/run_all.py and find your results in outputs/."]
    return lines


def main():
    chrome = next((shutil.which(c) for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)
    if not chrome:
        raise SystemExit("Google Chrome or Chromium is needed to print the PDFs")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name, *_ in TEAM:
            src = Path(tmp) / f"{name}.html"
            src.write_text(guide(name), encoding="utf-8")
            pdf = OUT / f"{name.replace(' ', '_')}_Study_Guide.pdf"
            subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
                            "--allow-file-access-from-files", f"--print-to-pdf={pdf}", src.as_uri()],
                           check=True, capture_output=True)
            print("wrote", pdf.relative_to(ROOT))


if __name__ == "__main__":
    main()
