"""Builds docs/Project_Overview.pdf: a plain-language introduction to the whole project.

Reuses the helpers and style of build_study_guides.py; query results are read
from outputs/, so run scripts/run_all.py first.
Run:  python3 scripts/build_overview.py
"""
import shutil
import subprocess
import tempfile
from pathlib import Path

from build_study_guides import CSS, FIG, IMG, ROOT, TEAM, box, fig, result, tbl

EXTRA_CSS = """
.big { font-size:12pt; line-height:1.55; }
.cards { display:flex; flex-wrap:wrap; gap:7pt; margin:8pt 0; }
.card { flex:1 1 30%; border:1px solid #cfe0d3; border-radius:6pt; padding:7pt 9pt; background:#f7fbf7; page-break-inside:avoid; }
.card b.t { display:block; color:#1e4d36; font-size:10.5pt; margin-bottom:2pt; }
.card .n { font-size:20pt; font-weight:800; color:#3f8f5f; line-height:1; }
.step { display:flex; gap:8pt; margin:6pt 0; page-break-inside:avoid; }
.step .k { flex:0 0 22pt; height:22pt; border-radius:11pt; background:#3f8f5f; color:#fff; font-weight:700; text-align:center; line-height:22pt; }
.step .b { flex:1; }
.tl td:first-child { white-space:nowrap; font-weight:600; color:#1e4d36; }
"""


def cards(items):
    return '<div class="cards">' + "".join(f'<div class="card"><b class="t">{t}</b>{b}</div>' for t, b in items) + "</div>"


def steps(items):
    return "".join(f'<div class="step"><div class="k">{i}</div><div class="b">{s}</div></div>' for i, s in enumerate(items, 1))


def page():
    names = ", ".join(t[0] for t in TEAM)
    h = []
    h.append(f"""<div class="cover"><div class="top">Information Modelling · Team project · Idea 7</div>
<div class="mid"><div class="title">The Plot<br/>That Split</div>
<div class="sub">Project overview — what this project is, what problem it solves, and how we solved it</div>
<div class="name" style="font-size:15pt">Farm land and crop history</div>
<div class="role">A database that never forgets the history of a piece of land, even after it is divided or merged.</div></div>
<div class="bot"><p><b>Team:</b> {names}</p><p>Read this first. It explains the project in plain words, then points to where every part lives.
The study guides (one per member) go deeper.</p></div></div>""")

    # 1. one-minute summary
    h.append(f"""<h1>The project in one minute</h1>
<p class="big">Our course, <b>Information Modelling</b>, asks every team to take a real-life business story, <b>model it</b> (find the things
the business talks about and how they are linked), turn the model into <b>clean database tables</b>, build the database with test data, and
write <b>queries</b> that prove it answers the business's questions.</p>
<p class="big">We chose <b>idea 7, "The Plot That Split"</b>: a farming cooperative whose land plots keep changing shape. Heirs divide a plot,
buyers merge plots, each season a plot is rented to a farmer and planted with a crop, watered from a shared canal, and tested for soil.
The cooperative wants the <b>full history of the exact piece of land</b>, even after its boundaries changed.</p>
{box("The one idea that solves it", "<p>Never edit a plot when its boundary changes. <b>Close</b> the old plot, <b>create</b> the new ones, and "
     "write down <b>how many m² of each old plot went into each new plot</b>. Like a family tree, but for land. Then the database can always walk "
     "back from today's plot to every older plot its soil came from, and read their crops, owners, water and soil tests.</p>", "key")}
{cards([("What we built", "<div class='n'>16</div>tables in 3NF, 3 views, 10 triggers"),
        ("Test data", "<div class='n'>500+</div>rows of fictional farms, people and seasons, with the tricky cases on purpose"),
        ("Questions answered", "<div class='n'>14</div>SQL queries, including the 3 the brief requires"),
        ("Proof it works", "<div class='n'>31</div>constraint tests + 12 data checks; one command prints <b>ALL GOOD</b>"),
        ("Documents", "<div class='n'>6</div>solution doc, E-R diagrams, normalization, problems log, citations, change drill"),
        ("Bonus", "<div class='n'>+5</div>system design: 6 services, 6 design patterns, critical flow, security")])}""")

    # 2. the assignment
    h.append(f"""<h1 class="part">1. What the course asks for</h1>
<p>The project text gives ten business stories; each team picks one. The work has four parts, plus an optional bonus:</p>
{tbl(["#", "Deliverable", "In plain words", "Where it is in our repo"], [
    ["1", "Solution document", "Explain the business, the questions we would ask the client, every entity, every relationship as two sentences, and the choices we made", "docs/01-solution-document.md"],
    ["2", "Database design", "E-R diagram, tables in 3NF with keys, normalization of two paper forms step by step, and a runnable SQL script", "docs/02, docs/03, sql/01_ddl.sql"],
    ["3", "Problems faced", "At least 5 real problems: what went wrong, why, how we fixed it, what we learned", "docs/04-problems-log.md (17 entries)"],
    ["4", "Data and queries", "15+ rows in the main tables with awkward cases, 8+ queries with saved results", "sql/02, sql/04, outputs/"],
    ["Bonus", "System design", "Design the database as a real application: services, architecture, patterns, one critical flow, security", "docs/system-design/"]])}
{tbl(["Graded item", "Marks", "What earns it"], [
    ["Correct functionality", "3", "The required queries give correct answers on our data"],
    ["Code quality", "2", "Clean SQL, clear names, correct keys and constraints, 3NF"],
    ["Features & completeness", "2", "Every part of the story modelled, difficult cases handled"],
    ["Input / output & logging", "1", "Scripts that load the data and saved query outputs"],
    ["Report & documentation", "2", "Solution document, E-R diagram, problems log"],
    ["Individual discussion", "5", "Each member answers alone; this mark can differ per person"],
    ["Bonus", "+5", "Only counted if the core is complete"]])}
{box("Three rules of the discussion", "<ul><li><b>Client interview:</b> at least 10 questions we would ask the client, with what we assumed.</li>"
     "<li><b>Surprise change request:</b> the instructor adds a new business rule; we must say what changes <i>before</i> touching the database.</li>"
     "<li><b>Everything must be explained:</b> anything from a tool, a book or a classmate must be understood and cited.</li></ul>")}""")

    # 3. the story
    h.append(f"""<h1 class="part">2. The story: why farm land is hard to model</h1>
<p>A cooperative looks after thousands of plots. Six things happen to them:</p>
{cards([("Split", "A father dies; his plot is divided between his heirs."),
        ("Merge", "A buyer purchases two neighbouring plots and joins them into one."),
        ("Rent", "Each season the plot may be rented to a different farmer."),
        ("Crop", "A crop is planned, then something is actually grown and harvested."),
        ("Water", "Plots take turns on shared canals, a few hours on a set day of the week."),
        ("Soil", "Samples are tested for pH, salinity and organic matter.")])}
<h2>A real example from our data: plot A1</h2>
{tbl(["Date", "What happened"], [
    ["Jan 2023", "Plot <b>A1</b> (8,400 m²) is owned by Ahmed Hassan. Wheat and then maize are grown on it."],
    ["1 Nov 2024", "Inheritance: A1 is split into <b>A1a</b> (5,000 m²) and <b>A1b</b> (3,400 m²). A1 is closed."],
    ["1 Nov 2025", "A1b is split again into <b>A1b1</b> (2,000 m²) and <b>A1b2</b> (1,400 m², with two co-owners)."],
    ["15 Mar 2026", "A buyer merges A1a with plot C1 into <b>AC</b> (11,000 m²)."],
    ["Today", "A farmer renting <b>A1b1</b> asks the cooperative: <i>what was grown on my land before, and how was the soil?</i>"]])}
<p>If the database had simply <b>edited</b> A1 into A1b1, everything before 2025 would be gone. Our design keeps it:</p>
{fig(IMG / "lineage.png", "The land family tree of our sample data. Each arrow is one row of plot_lineage, with the m² that moved.", "100%;max-height:115mm")}""")

    # 4. the model
    h.append(f"""<h1 class="part">3. What we modelled</h1>
<p>Modelling means finding the <b>things</b> the business talks about (entities) and the <b>links</b> between them (relationships). We found
16 tables, grouped into five business areas:</p>
{tbl(["Area", "Tables", "What they record"], [
    ["Land & Lineage", "plot, land_event, plot_lineage", "Each plot's area and life dates; each split or merge; how many m² went from which old plot to which new one"],
    ["People & Tenancy", "person, ownership, tenancy", "One table for every person; who owned which plot, when, with what share; who rented it in which season and for how much"],
    ["Seasons & Crops", "season, crop, crop_plan, actual_crop", "Winter and summer seasons; what was planned versus what really grew, with the yield"],
    ["Inputs & Recall", "input_product, input_lot, input_application", "Fertilizer products, delivery lots, and which lot was spread on which plot, so a bad lot can be recalled"],
    ["Water & Soil", "canal, irrigation_turn, soil_sample", "Canals, the weekly turn schedule (canal, week, day, plot, hours) and soil test results"]])}
{fig(IMG / "er-conceptual.png", "Conceptual E-R diagram: the things of the story and how they relate.", "88%")}
<h2>Design choices worth remembering</h2>
<ul><li><b>One person table.</b> Being an owner or a tenant is a role, not a kind of person; one person can be both.</li>
<li><b>Plan and actual are separate.</b> What was planned and what really grew are different facts; they can differ, or nothing may be planted.</li>
<li><b>Area, not percentage, on lineage.</b> From areas we can check that no m² was lost in a split or merge.</li>
<li><b>No "split/merge" type column.</b> It can be worked out by counting old and new plots, so storing it would only risk disagreement.</li>
<li><b>A season belongs to the plot that existed when it started.</b> A plot split mid-season keeps that season's crop.</li></ul>
{fig(IMG / "er-logical.png", "Logical E-R diagram: every table with its primary key (PK) and foreign keys (FK).")}""")

    # 5. concepts
    h.append(f"""<h1 class="part">4. The key ideas, in simple words</h1>
{tbl(["Term", "Meaning", "Example from our project"], [
    ["Entity", "A kind of thing the business keeps facts about", "PLOT, PERSON, CANAL"],
    ["Relationship", "A link between entities, said as two must/may sentences", "Each PLOT must be owned by one or more PERSONs; each PERSON may own one or more PLOTs"],
    ["Many-to-many", "Both sides can have many; needs a table in the middle", "Persons ↔ plots, canals ↔ plots"],
    ["Intersection entity", "The table in the middle; it carries its own facts", "OWNERSHIP (dates, share), IRRIGATION_TURN (week, day, hours)"],
    ["Primary key (PK)", "The column(s) that identify one row", "tenancy: (plot_id, season_id) — one tenant per plot per season"],
    ["Foreign key (FK)", "A column that must point to an existing row of another table", "tenancy.tenant_id → person"],
    ["Normalization / 3NF", "Splitting data so each fact is stored once: no repeating groups (1NF), no dependence on part of a key (2NF), no dependence on a non-key column (3NF)", "A tenant's phone lives in PERSON, not on every tenancy row"],
    ["Constraint / CHECK", "A rule the database refuses to break", "pH between 0 and 14; harvest not before sowing"],
    ["Trigger", "A rule that needs to look at other rows", "Co-owner shares may never exceed 100%"],
    ["View", "A saved query that looks like a table", "v_plot_season: which plots exist in which season"],
    ["Recursive query", "A query that repeats itself to climb a tree", "From A1b1 up to A1b, then A1"]])}
<h2>Normalization in practice</h2>
<p>We took two real paper forms the cooperative would use — the <b>season record sheet</b> and the <b>canal weekly turn sheet</b> — and
cleaned them step by step into our tables: remove totals and repeating groups (1NF), move facts that depend on only part of a key (2NF),
move facts that depend on another non-key column (3NF). The full walk-through is in <code>docs/03-relational-model-and-normalization.md</code>.</p>""")

    # 6. queries
    h.append(f"""<h1 class="part">5. The questions the database answers</h1>
<p>The brief requires three questions. Here they are with the real answers from our test data.</p>
<h2>Q1 — What was grown on the land that is now plot A1b1, even before it was split?</h2>
<p>The query climbs the land family tree from A1b1 to A1b to A1, and lists every crop on the way. It also works out which part of an old plot's
harvest belongs to today's land: only 2,000 of A1's 8,400 m² became A1b1, so 23.8% of A1's wheat counts.</p>
{result("Q1a")}
<h2>Q2 — Which plots were watered from Nasr Canal in week 21 of 2026?</h2>
{result("Q2a")}
<h2>Q3 — Which farmers rented two plots from the same owner in the same season?</h2>
{result("Q3")}
<h2>Eleven more questions prove the tricky cases</h2>
{tbl(["Query", "Question"], [
    ["Q4", "Who is both an owner and a tenant?"], ["Q5", "Yield per crop, in kg per m²"],
    ["Q6", "Where did the real crop differ from the plan, or nothing was planted?"],
    ["Q7", "A fertilizer lot is recalled: which plots today contain treated land, and how many m²?"],
    ["Q8", "Which current plots have a soil alert (high pH or salinity)?"],
    ["Q9", "Soil history of today's plot, including samples taken before it was split"],
    ["Q10", "Plots watered by two canals in the same week"], ["Q11", "Plots left fallow in a season"],
    ["Q12", "Rent income per owner, split between co-owners by their share"],
    ["Q13", "The full history of one piece of land: owners, tenants, crops, fertilizer, water and soil"],
    ["Q14", "Canals with no turns at all"]])}
<h2>The awkward cases in our data, on purpose</h2>
<ul><li>A plot split, and one of its parts split again; a split into three parts.</li>
<li>A merge in the middle of a season; a plot split and later joined back together (the "diamond").</li>
<li>Two plots re-divided into two different plots in one event.</li>
<li>Co-owners with shares, a person who is both owner and tenant, people with missing phone or national id.</li>
<li>Fallow land, plans that changed, a plot on two canals, a canal with no turns, soil samples taken before a split.</li></ul>""")

    # 7. proof
    h.append(f"""<h1 class="part">6. How we prove it works</h1>
<p>One command rebuilds everything from scratch and checks it:</p>
<pre>python3 scripts/run_all.py      # Python 3 only, nothing to install — last line: ALL GOOD</pre>
{steps(["<b>Build</b> the database from <code>sql/01_ddl.sql</code> (tables, keys, rules) and load <code>sql/02_load_data.sql</code> (the test data).",
        "<b>Check</b> the data with 12 quality checks, e.g. \"areas add up in every split\" and \"every plot has an owner from its first day\". Each must find nothing wrong.",
        "<b>Ask</b> all the queries and compare every answer with the expected answer written in the script.",
        "<b>Attack</b> the database with 31 tests: bad data (an impossible date, shares above 100%, a crop on a plot that did not exist yet) must be refused for the right reason, and legal data must be accepted.",
        "<b>Test the tests:</b> deliberately break the data to prove the checks really catch problems.",
        "<b>Save</b> every result in <code>outputs/</code>, so the evidence is there even without running anything."])}
<p>We used <b>SQLite</b> through Python's standard library, so anyone can run it with no installation. The problems we met on the way — and what
they taught us — are in the problems log (17 entries).</p>""")

    # 8. bonus
    h.append(f"""<h1 class="part">7. The bonus: turning the database into a real system</h1>
<p>The bonus asks: if this database became a real application for the cooperative, how would we build it? We split it into <b>six services</b>,
each responsible for one business area and the only one allowed to write its own tables:</p>
{tbl(["Service", "Its job", "Its tables"], [
    ["Land Registry", "Records every split, merge and new plot", "plot, land_event, plot_lineage"],
    ["Tenure", "Knows who owns and who rents each plot at any date", "person, ownership, tenancy"],
    ["Agronomy", "Seasons, crop plans, sowing, harvest", "season, crop, crop_plan, actual_crop"],
    ["Inputs & Recall", "Traces fertilizer lots to the land", "input_product, input_lot, input_application"],
    ["Water & Soil", "Canal schedule and soil tests", "canal, irrigation_turn, soil_sample"],
    ["Land History", "Answers history questions fast from its own copy", "a read model built from events"]])}
{fig(FIG / "Figure-1-System-architecture.png", "The architecture: web, mobile and admin apps reach the services only through the API gateway; services tell each other what happened through an event bus.")}
<h2>Six design patterns, each tied to our story</h2>
{tbl(["Pattern", "Problem it solves in our story"], [
    ["API Gateway", "Three apps and seven user roles go through one door that checks sign-in, roles and logs every change"],
    ["Database per Service", "Only Land Registry may change land history; water schedules and crop plans change for other reasons"],
    ["Strategy + Factory Method", "A split, a merge and a re-division follow different area rules, chosen from the number of old and new plots"],
    ["Observer", "One split has five consequences (new owners, season stays, turns stop, history grows, people notified) without the registry knowing them"],
    ["State", "A closed plot is history: it refuses to be split or closed again"],
    ["Repository", "The complex recursive lineage query is written once, behind one interface"]])}
<h2>The critical flow: split a plot between two heirs</h2>
{fig(FIG / "Figure-6-Critical-flow.png", "From the registrar's click to the saved data, and what each other service does afterwards.")}
<p>If one service is down, the split is still saved safely: messages wait on the bus and are delivered later, and nightly checks catch anything missed.
User roles (registrar, agronomist, irrigation officer, field staff, farmer, owner, auditor) each see and do only what they need.
The full 8-page design is <code>docs/system-design/Idea7_System_Design.pdf</code>.</p>""")

    # 9. map + team
    h.append(f"""<h1 class="part">8. Where everything is, and who explains what</h1>
{tbl(["Path", "What you find there"], [
    ["README.md", "Start page: how to run, and links to every deliverable"],
    ["docs/01-solution-document.md", "The business, 18 client questions and assumptions, entities, relationships, design decisions"],
    ["docs/02-er-diagrams.md, docs/images/", "Conceptual, resolved and logical E-R diagrams, and the lineage picture"],
    ["docs/03-relational-model-and-normalization.md", "The tables in relational notation and two normalizations from paper forms to 3NF"],
    ["docs/04-problems-log.md", "17 problems: what went wrong, why, the fix, the lesson"],
    ["docs/05-citations-and-ai-use.md", "Sources and tools we used, cited"],
    ["docs/06-change-request-drill.md", "How to answer the surprise rule, with six worked examples"],
    ["sql/", "01 tables and rules, 02 test data, 03 quality checks, 04 queries"],
    ["scripts/run_all.py, outputs/", "The one-command test run and its saved results"],
    ["docs/system-design/", "The bonus document and the editable diagrams"],
    ["docs/study-guides/", "One detailed study guide per team member"]])}
<h2>The team — equal shares, no leader</h2>
{tbl(["Member", "Core area", "Required query", "Bonus"], [list(t) for t in TEAM])}
{box("How to get ready for the discussion", "<ol><li>Read this overview until you can tell the story of plot A1 without notes.</li>"
     "<li>Study your own guide in <code>docs/study-guides/</code> and practise its questions out loud.</li>"
     "<li>Run <code>python3 scripts/run_all.py</code> and find your queries in <code>outputs/query_results.txt</code>.</li>"
     "<li>Practise the change request: say what changes in entities, relationships and tables <i>before</i> touching the SQL.</li>"
     "<li>Ask each other questions across areas: anyone may be asked about any part.</li></ol>", "key")}""")
    return f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>The Plot That Split — Project overview</title><style>{CSS}{EXTRA_CSS}</style></head><body>{"".join(h)}</body></html>'


def main():
    chrome = next((shutil.which(c) for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)
    if not chrome:
        raise SystemExit("Google Chrome or Chromium is needed to print the PDF")
    pdf = ROOT / "docs" / "Project_Overview.pdf"
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "overview.html"
        src.write_text(page(), encoding="utf-8")
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
                        "--allow-file-access-from-files", f"--print-to-pdf={pdf}", src.as_uri()], check=True, capture_output=True)
    print("wrote", pdf.relative_to(ROOT))


if __name__ == "__main__":
    main()
