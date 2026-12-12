-- ============================================================================
-- The Plot That Split: farm land and crop history
-- 01_ddl.sql : schema (SQLite 3.35+), 3NF, keys and constraints
--
-- Conventions
--   * Table names are singular nouns in snake_case, same names as the E-R entities.
--   * Dates are TEXT in ISO format YYYY-MM-DD (SQLite has no DATE type). Every date
--     column has CHECK (col GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND col = COALESCE(date(julianday(col)), '')) so malformed or impossible dates are rejected.
--   * end_date / closed_on = NULL means "still open".
--   * Foreign keys are OFF by default in SQLite: the pragma below turns them on
--     (the runner script turns it on for every connection too).
-- ============================================================================
PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------------
-- PEOPLE
-- One table for everybody. Being an owner or a tenant is a ROLE played through
-- OWNERSHIP / TENANCY, not a kind of person (an owner can also rent land).
-- ---------------------------------------------------------------------------
CREATE TABLE person (
    person_id    INTEGER PRIMARY KEY,
    full_name    TEXT    NOT NULL,
    phone        TEXT,
    national_id  TEXT    UNIQUE            -- candidate key, may be unknown (NULL)
);

-- ---------------------------------------------------------------------------
-- LAND: plots, land events, lineage
-- A plot is never edited when its boundary changes. The old plot is CLOSED and
-- new plots are registered; PLOT_LINEAGE records which land went where.
-- ---------------------------------------------------------------------------
CREATE TABLE plot (
    plot_id        INTEGER PRIMARY KEY,
    plot_code      TEXT    NOT NULL UNIQUE,
    area_m2        INTEGER NOT NULL CHECK (area_m2 > 0),
    registered_on  TEXT    NOT NULL CHECK (registered_on GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND registered_on = COALESCE(date(julianday(registered_on)), '')),
    closed_on      TEXT             CHECK (closed_on GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND closed_on = COALESCE(date(julianday(closed_on)), '')),
    CHECK (closed_on IS NULL OR closed_on > registered_on)
);

CREATE TABLE land_event (
    event_id      INTEGER PRIMARY KEY,
    event_date    TEXT NOT NULL CHECK (event_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND event_date = COALESCE(date(julianday(event_date)), '')),
    event_reason  TEXT NOT NULL,           -- inheritance, sale and merge, ...
    deed_ref      TEXT UNIQUE              -- registry deed number, if known
);

-- Which part of which old plot went into which new plot, in one land event.
-- A split = one parent, several children. A merge = several parents, one child.
-- Whether an event is a split or a merge is NOT stored: it is derivable by
-- counting parents and children (see docs/01-solution-document.md, section 7 "derivable columns").
CREATE TABLE plot_lineage (
    event_id            INTEGER NOT NULL REFERENCES land_event(event_id),
    parent_plot_id      INTEGER NOT NULL REFERENCES plot(plot_id),
    child_plot_id       INTEGER NOT NULL REFERENCES plot(plot_id),
    area_m2_transferred INTEGER NOT NULL CHECK (area_m2_transferred > 0),
    PRIMARY KEY (event_id, parent_plot_id, child_plot_id),
    CHECK (parent_plot_id <> child_plot_id)
);

-- ---------------------------------------------------------------------------
-- OWNERSHIP (owner and period; share allows co-owners)
-- ---------------------------------------------------------------------------
CREATE TABLE ownership (
    plot_id     INTEGER NOT NULL REFERENCES plot(plot_id),
    person_id   INTEGER NOT NULL REFERENCES person(person_id),
    start_date  TEXT    NOT NULL CHECK (start_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND start_date = COALESCE(date(julianday(start_date)), '')),
    end_date    TEXT             CHECK (end_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND end_date = COALESCE(date(julianday(end_date)), '')),  -- last day owned
    share_pct   INTEGER NOT NULL DEFAULT 100 CHECK (share_pct BETWEEN 1 AND 100),
    PRIMARY KEY (plot_id, person_id, start_date),
    CHECK (end_date IS NULL OR end_date >= start_date)
);

-- ---------------------------------------------------------------------------
-- SEASONS and which plots exist in a season
-- ---------------------------------------------------------------------------
CREATE TABLE season (
    season_id    INTEGER PRIMARY KEY,
    season_name  TEXT NOT NULL UNIQUE,
    season_kind  TEXT NOT NULL CHECK (season_kind IN ('WINTER', 'SUMMER')),
    start_date   TEXT NOT NULL UNIQUE CHECK (start_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND start_date = COALESCE(date(julianday(start_date)), '')),
    end_date     TEXT NOT NULL CHECK (end_date   GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND end_date = COALESCE(date(julianday(end_date)), '')),
    CHECK (end_date > start_date)
);

-- Business rule (assumption 9 in docs/01-solution-document.md): a plot belongs to a season if it was registered
-- on or before the season start and was not closed on or before the season start.
-- So a plot closed in the middle of a season still counts for that whole season,
-- and a plot registered in the middle of a season first counts in the NEXT one.
CREATE VIEW v_plot_season AS
SELECT p.plot_id, p.plot_code, p.area_m2, s.season_id, s.season_name
FROM plot p
JOIN season s
  ON p.registered_on <= s.start_date
 AND (p.closed_on IS NULL OR p.closed_on > s.start_date);

-- ---------------------------------------------------------------------------
-- TENANCY: one tenant per plot per season (assumptions 6 and 7)
-- ---------------------------------------------------------------------------
CREATE TABLE tenancy (
    plot_id    INTEGER NOT NULL REFERENCES plot(plot_id),
    season_id  INTEGER NOT NULL REFERENCES season(season_id),
    tenant_id  INTEGER NOT NULL REFERENCES person(person_id),
    rent_egp   INTEGER NOT NULL CHECK (rent_egp >= 0),
    PRIMARY KEY (plot_id, season_id)
);

-- ---------------------------------------------------------------------------
-- CROPS: plan and actual are different facts (assumption 10: one crop per
-- plot per season; key = plot + season)
-- ---------------------------------------------------------------------------
CREATE TABLE crop (
    crop_id    INTEGER PRIMARY KEY,
    crop_name  TEXT NOT NULL UNIQUE
);

CREATE TABLE crop_plan (
    plot_id    INTEGER NOT NULL REFERENCES plot(plot_id),
    season_id  INTEGER NOT NULL REFERENCES season(season_id),
    crop_id    INTEGER NOT NULL REFERENCES crop(crop_id),
    PRIMARY KEY (plot_id, season_id)
);

CREATE TABLE actual_crop (
    plot_id       INTEGER NOT NULL REFERENCES plot(plot_id),
    season_id     INTEGER NOT NULL REFERENCES season(season_id),
    crop_id       INTEGER NOT NULL REFERENCES crop(crop_id),
    sown_on       TEXT NOT NULL CHECK (sown_on GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND sown_on = COALESCE(date(julianday(sown_on)), '')),
    harvested_on  TEXT          CHECK (harvested_on GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND harvested_on = COALESCE(date(julianday(harvested_on)), '')),
    yield_kg      INTEGER       CHECK (yield_kg >= 0),   -- NULL = not harvested / failed
    PRIMARY KEY (plot_id, season_id),
    CHECK (harvested_on IS NULL OR harvested_on >= sown_on)
);

-- ---------------------------------------------------------------------------
-- INPUTS: product -> lot -> application on a plot (lot traceability)
-- ---------------------------------------------------------------------------
CREATE TABLE input_product (
    product_id    INTEGER PRIMARY KEY,
    product_name  TEXT NOT NULL UNIQUE,
    product_kind  TEXT NOT NULL CHECK (product_kind IN ('FERTILIZER', 'ORGANIC', 'PESTICIDE'))
);

CREATE TABLE input_lot (
    lot_id         INTEGER PRIMARY KEY,
    lot_code       TEXT    NOT NULL UNIQUE,
    product_id     INTEGER NOT NULL REFERENCES input_product(product_id),
    supplier_name  TEXT    NOT NULL,
    received_on    TEXT    NOT NULL CHECK (received_on GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND received_on = COALESCE(date(julianday(received_on)), ''))
);

CREATE TABLE input_application (
    plot_id     INTEGER NOT NULL REFERENCES plot(plot_id),
    lot_id      INTEGER NOT NULL REFERENCES input_lot(lot_id),
    applied_on  TEXT    NOT NULL CHECK (applied_on GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND applied_on = COALESCE(date(julianday(applied_on)), '')),
    quantity_kg INTEGER NOT NULL CHECK (quantity_kg > 0),
    PRIMARY KEY (plot_id, lot_id, applied_on)
);

-- ---------------------------------------------------------------------------
-- WATER: canals and the weekly turn schedule
-- The week is stored as two explicit columns (ISO year + ISO week number)
-- because SQLite has no portable ISO-week function. One turn = one canal,
-- one week, one day of that week; that key means a canal serves one plot at a
-- time. A plot may appear on two canals in the same week.
-- ---------------------------------------------------------------------------
CREATE TABLE canal (
    canal_id        INTEGER PRIMARY KEY,
    canal_name      TEXT    NOT NULL UNIQUE,
    max_flow_l_s    INTEGER CHECK (max_flow_l_s > 0)
);

CREATE TABLE irrigation_turn (
    canal_id         INTEGER NOT NULL REFERENCES canal(canal_id),
    iso_year         INTEGER NOT NULL CHECK (iso_year BETWEEN 2000 AND 2100),
    iso_week         INTEGER NOT NULL CHECK (iso_week BETWEEN 1 AND 53),
    turn_day         INTEGER NOT NULL CHECK (turn_day BETWEEN 1 AND 7),  -- 1 = Monday
    plot_id          INTEGER NOT NULL REFERENCES plot(plot_id),
    hours_allotted   INTEGER NOT NULL CHECK (hours_allotted BETWEEN 1 AND 24),
    PRIMARY KEY (canal_id, iso_year, iso_week, turn_day),
    -- an ISO year has a week 53 only if 1 January or 31 December is a Thursday
    CHECK (iso_week <= 52
           OR strftime('%w', iso_year || '-01-01') = '4'
           OR strftime('%w', iso_year || '-12-31') = '4')
);

-- ---------------------------------------------------------------------------
-- SOIL
-- ---------------------------------------------------------------------------
CREATE TABLE soil_sample (
    sample_id             INTEGER PRIMARY KEY,
    plot_id               INTEGER NOT NULL REFERENCES plot(plot_id),
    sampled_on            TEXT    NOT NULL CHECK (sampled_on GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND sampled_on = COALESCE(date(julianday(sampled_on)), '')),
    ph                    REAL    NOT NULL CHECK (ph BETWEEN 0 AND 14),
    salinity_ds_m         REAL    NOT NULL CHECK (salinity_ds_m >= 0),
    organic_matter_pct    REAL    NOT NULL CHECK (organic_matter_pct BETWEEN 0 AND 100),
    UNIQUE (plot_id, sampled_on)
);

-- ---------------------------------------------------------------------------
-- Helpful indexes (the primary keys already index their leading columns)
-- ---------------------------------------------------------------------------
CREATE INDEX ix_lineage_child   ON plot_lineage(child_plot_id);
CREATE INDEX ix_ownership_person ON ownership(person_id);
CREATE INDEX ix_tenancy_tenant  ON tenancy(tenant_id);
CREATE INDEX ix_turn_plot       ON irrigation_turn(plot_id);
CREATE INDEX ix_soil_plot       ON soil_sample(plot_id);

-- ---------------------------------------------------------------------------
-- VIEWS: the full history of the exact piece of land
-- v_plot_ancestry: every (current or old) plot with all the plots its land came
-- from, itself included. UNION removes duplicates when a piece is re-merged.
-- v_land_history: one list of everything that happened on that land.
-- ---------------------------------------------------------------------------
CREATE VIEW v_plot_ancestry AS
WITH RECURSIVE a(plot_id, source_plot_id) AS (
    SELECT plot_id, plot_id FROM plot
    UNION
    SELECT a.plot_id, l.parent_plot_id
    FROM a JOIN plot_lineage l ON l.child_plot_id = a.source_plot_id
)
SELECT plot_id, source_plot_id FROM a;

CREATE VIEW v_land_history AS
SELECT p.plot_code, h.happened_on, src.plot_code AS on_plot, h.kind, h.detail
FROM v_plot_ancestry va
JOIN plot p   ON p.plot_id   = va.plot_id
JOIN plot src ON src.plot_id = va.source_plot_id
JOIN (
    SELECT o.plot_id, o.start_date AS happened_on, 'owner' AS kind,
           pe.full_name || ' (' || o.share_pct || '%)' AS detail
    FROM ownership o JOIN person pe ON pe.person_id = o.person_id
    UNION ALL
    SELECT t.plot_id, s.start_date, 'tenant', pe.full_name
    FROM tenancy t JOIN season s ON s.season_id = t.season_id
    JOIN person pe ON pe.person_id = t.tenant_id
    UNION ALL
    SELECT c.plot_id, c.sown_on, 'crop', cr.crop_name
    FROM actual_crop c JOIN crop cr ON cr.crop_id = c.crop_id
    UNION ALL
    SELECT a.plot_id, a.applied_on, 'input', pr.product_name || ', lot ' || l.lot_code
    FROM input_application a JOIN input_lot l ON l.lot_id = a.lot_id
    JOIN input_product pr ON pr.product_id = l.product_id
    UNION ALL
    SELECT t.plot_id,
           date(t.iso_year || '-01-04',
                '-' || ((CAST(strftime('%w', t.iso_year || '-01-04') AS INTEGER) + 6) % 7) || ' days',
                '+' || ((t.iso_week - 1) * 7 + t.turn_day - 1) || ' days'),
           'irrigation', c.canal_name
    FROM irrigation_turn t JOIN canal c ON c.canal_id = t.canal_id
    UNION ALL
    SELECT x.plot_id, x.sampled_on, 'soil', 'pH ' || x.ph || ', salinity ' || x.salinity_ds_m
    FROM soil_sample x
) h ON h.plot_id = va.source_plot_id;

-- ---------------------------------------------------------------------------
-- TRIGGERS: rules that plain keys and CHECKs cannot express in SQLite.
-- Each rule has an INSERT and an UPDATE version, so an UPDATE cannot bypass it.
-- (Changing plot or season dates is caught afterwards by check C12.)
-- ---------------------------------------------------------------------------

-- The same person cannot own the same plot twice in overlapping periods.
CREATE TRIGGER trg_ownership_no_overlap
BEFORE INSERT ON ownership
WHEN EXISTS (
    SELECT 1 FROM ownership o
    WHERE o.plot_id = NEW.plot_id AND o.person_id = NEW.person_id
      AND o.start_date <= COALESCE(NEW.end_date, '9999-12-31')
      AND COALESCE(o.end_date, '9999-12-31') >= NEW.start_date)
BEGIN
    SELECT RAISE(ABORT, 'ownership periods of one person on one plot must not overlap');
END;

-- On no single date may the shares on one plot exceed 100%. The total can only
-- rise on a date where some ownership starts, so those dates are the ones tested.
CREATE TRIGGER trg_ownership_share_limit
BEFORE INSERT ON ownership
WHEN EXISTS (
    SELECT 1 FROM (
        SELECT NEW.start_date AS d
        UNION
        SELECT o.start_date FROM ownership o
        WHERE o.plot_id = NEW.plot_id
          AND o.start_date BETWEEN NEW.start_date AND COALESCE(NEW.end_date, '9999-12-31')) x
    WHERE (SELECT COALESCE(SUM(o.share_pct), 0) FROM ownership o
           WHERE o.plot_id = NEW.plot_id
             AND o.start_date <= x.d AND COALESCE(o.end_date, '9999-12-31') >= x.d)
          + NEW.share_pct > 100)
BEGIN
    SELECT RAISE(ABORT, 'co-owner shares on one plot would exceed 100% on some date');
END;

-- The same person cannot own the same plot twice in overlapping periods.
CREATE TRIGGER trg_ownership_no_overlap_upd
BEFORE UPDATE ON ownership
WHEN EXISTS (
    SELECT 1 FROM ownership o
    WHERE o.plot_id = NEW.plot_id AND o.person_id = NEW.person_id AND o.rowid <> OLD.rowid
      AND o.start_date <= COALESCE(NEW.end_date, '9999-12-31')
      AND COALESCE(o.end_date, '9999-12-31') >= NEW.start_date)
BEGIN
    SELECT RAISE(ABORT, 'ownership periods of one person on one plot must not overlap');
END;

-- On no single date may the shares on one plot exceed 100%. The total can only
-- rise on a date where some ownership starts, so those dates are the ones tested.
CREATE TRIGGER trg_ownership_share_limit_upd
BEFORE UPDATE ON ownership
WHEN EXISTS (
    SELECT 1 FROM (
        SELECT NEW.start_date AS d
        UNION
        SELECT o.start_date FROM ownership o
        WHERE o.plot_id = NEW.plot_id AND o.rowid <> OLD.rowid
          AND o.start_date BETWEEN NEW.start_date AND COALESCE(NEW.end_date, '9999-12-31')) x
    WHERE (SELECT COALESCE(SUM(o.share_pct), 0) FROM ownership o
           WHERE o.plot_id = NEW.plot_id AND o.rowid <> OLD.rowid
             AND o.start_date <= x.d AND COALESCE(o.end_date, '9999-12-31') >= x.d)
          + NEW.share_pct > 100)
BEGIN
    SELECT RAISE(ABORT, 'co-owner shares on one plot would exceed 100% on some date');
END;

-- Tenancy, plan and actual crop only make sense for a plot that exists in that season.
CREATE TRIGGER trg_tenancy_plot_in_season
BEFORE INSERT ON tenancy
WHEN NOT EXISTS (SELECT 1 FROM v_plot_season v WHERE v.plot_id = NEW.plot_id AND v.season_id = NEW.season_id)
BEGIN
    SELECT RAISE(ABORT, 'plot does not exist in this season');
END;

CREATE TRIGGER trg_tenancy_plot_in_season_upd
BEFORE UPDATE ON tenancy
WHEN NOT EXISTS (SELECT 1 FROM v_plot_season v WHERE v.plot_id = NEW.plot_id AND v.season_id = NEW.season_id)
BEGIN
    SELECT RAISE(ABORT, 'plot does not exist in this season');
END;

CREATE TRIGGER trg_plan_plot_in_season
BEFORE INSERT ON crop_plan
WHEN NOT EXISTS (SELECT 1 FROM v_plot_season v WHERE v.plot_id = NEW.plot_id AND v.season_id = NEW.season_id)
BEGIN
    SELECT RAISE(ABORT, 'plot does not exist in this season');
END;

CREATE TRIGGER trg_plan_plot_in_season_upd
BEFORE UPDATE ON crop_plan
WHEN NOT EXISTS (SELECT 1 FROM v_plot_season v WHERE v.plot_id = NEW.plot_id AND v.season_id = NEW.season_id)
BEGIN
    SELECT RAISE(ABORT, 'plot does not exist in this season');
END;

CREATE TRIGGER trg_actual_plot_in_season
BEFORE INSERT ON actual_crop
WHEN NOT EXISTS (SELECT 1 FROM v_plot_season v WHERE v.plot_id = NEW.plot_id AND v.season_id = NEW.season_id)
BEGIN
    SELECT RAISE(ABORT, 'plot does not exist in this season');
END;

CREATE TRIGGER trg_actual_plot_in_season_upd
BEFORE UPDATE ON actual_crop
WHEN NOT EXISTS (SELECT 1 FROM v_plot_season v WHERE v.plot_id = NEW.plot_id AND v.season_id = NEW.season_id)
BEGIN
    SELECT RAISE(ABORT, 'plot does not exist in this season');
END;
