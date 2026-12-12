-- 04_queries.sql : the queries that prove the model works.
-- Q1, Q2, Q3 are the three queries required by the project text (idea 7).
-- Q4 to Q14 are ours. The runner splits this file at the "-- @Q" markers and
-- saves every result in outputs/query_results.txt.
--
-- Vocabulary used below (all defined in docs/01-solution-document.md):
--   "owner at season start" : the ownership row with start_date <= season.start_date
--                             and (end_date is NULL or end_date >= season.start_date).
--   "same owner"            : a co-owner counts as an owner. If a plot has two owners,
--                             it counts once for each of them.

-- Query 1 columns: yield_whole_source_kg is the harvest of the WHOLE source plot.
-- yield_for_this_land_kg is the part that belongs to the land now in the asked plot,
-- assuming the yield was even over the source plot.

-- @Q1a REQUIRED. Crop history of the land that is now plot A1b1, including before it was split.
WITH RECURSIVE anc(plot_id, weight, fwd_w, depth) AS (
    SELECT plot_id, 1.0, 1.0, 0 FROM plot WHERE plot_code = 'A1b1'
    UNION ALL
    SELECT l.parent_plot_id,
           anc.weight * l.area_m2_transferred * 1.0 / c.area_m2,     -- part of A1b1 that came from there
           anc.fwd_w  * l.area_m2_transferred * 1.0 / par.area_m2,   -- part of that source now in A1b1
           anc.depth + 1
    FROM anc
    JOIN plot_lineage l ON l.child_plot_id = anc.plot_id
    JOIN plot c         ON c.plot_id       = anc.plot_id
    JOIN plot par       ON par.plot_id     = l.parent_plot_id
),
land AS (
    SELECT plot_id, SUM(weight) AS share_of_plot, SUM(fwd_w) AS share_of_source, MIN(depth) AS generations_back
    FROM anc GROUP BY plot_id
)
SELECT s.season_name, p.plot_code AS grown_on_plot, land.generations_back,
       ROUND(land.share_of_plot, 3) AS share_of_plot, cr.crop_name,
       a.yield_kg AS yield_whole_source_kg,
       ROUND(land.share_of_source, 3) AS share_of_source,
       CAST(ROUND(a.yield_kg * land.share_of_source) AS INTEGER) AS yield_for_this_land_kg
FROM land
JOIN plot p         ON p.plot_id   = land.plot_id
JOIN actual_crop a  ON a.plot_id   = land.plot_id
JOIN season s       ON s.season_id = a.season_id
JOIN crop cr        ON cr.crop_id  = a.crop_id
ORDER BY s.start_date, p.plot_code;

-- @Q1b REQUIRED (a split-off part later merged with another plot)
WITH RECURSIVE anc(plot_id, weight, fwd_w, depth) AS (
    SELECT plot_id, 1.0, 1.0, 0 FROM plot WHERE plot_code = 'AC'
    UNION ALL
    SELECT l.parent_plot_id,
           anc.weight * l.area_m2_transferred * 1.0 / c.area_m2,     -- part of AC that came from there
           anc.fwd_w  * l.area_m2_transferred * 1.0 / par.area_m2,   -- part of that source now in AC
           anc.depth + 1
    FROM anc
    JOIN plot_lineage l ON l.child_plot_id = anc.plot_id
    JOIN plot c         ON c.plot_id       = anc.plot_id
    JOIN plot par       ON par.plot_id     = l.parent_plot_id
),
land AS (
    SELECT plot_id, SUM(weight) AS share_of_plot, SUM(fwd_w) AS share_of_source, MIN(depth) AS generations_back
    FROM anc GROUP BY plot_id
)
SELECT s.season_name, p.plot_code AS grown_on_plot, land.generations_back,
       ROUND(land.share_of_plot, 3) AS share_of_plot, cr.crop_name,
       a.yield_kg AS yield_whole_source_kg,
       ROUND(land.share_of_source, 3) AS share_of_source,
       CAST(ROUND(a.yield_kg * land.share_of_source) AS INTEGER) AS yield_for_this_land_kg
FROM land
JOIN plot p         ON p.plot_id   = land.plot_id
JOIN actual_crop a  ON a.plot_id   = land.plot_id
JOIN season s       ON s.season_id = a.season_id
JOIN crop cr        ON cr.crop_id  = a.crop_id
ORDER BY s.start_date, p.plot_code;

-- @Q1c REQUIRED (split, then the pieces joined again: the source must appear once)
WITH RECURSIVE anc(plot_id, weight, fwd_w, depth) AS (
    SELECT plot_id, 1.0, 1.0, 0 FROM plot WHERE plot_code = 'F1m'
    UNION ALL
    SELECT l.parent_plot_id,
           anc.weight * l.area_m2_transferred * 1.0 / c.area_m2,     -- part of F1m that came from there
           anc.fwd_w  * l.area_m2_transferred * 1.0 / par.area_m2,   -- part of that source now in F1m
           anc.depth + 1
    FROM anc
    JOIN plot_lineage l ON l.child_plot_id = anc.plot_id
    JOIN plot c         ON c.plot_id       = anc.plot_id
    JOIN plot par       ON par.plot_id     = l.parent_plot_id
),
land AS (
    SELECT plot_id, SUM(weight) AS share_of_plot, SUM(fwd_w) AS share_of_source, MIN(depth) AS generations_back
    FROM anc GROUP BY plot_id
)
SELECT s.season_name, p.plot_code AS grown_on_plot, land.generations_back,
       ROUND(land.share_of_plot, 3) AS share_of_plot, cr.crop_name,
       a.yield_kg AS yield_whole_source_kg,
       ROUND(land.share_of_source, 3) AS share_of_source,
       CAST(ROUND(a.yield_kg * land.share_of_source) AS INTEGER) AS yield_for_this_land_kg
FROM land
JOIN plot p         ON p.plot_id   = land.plot_id
JOIN actual_crop a  ON a.plot_id   = land.plot_id
JOIN season s       ON s.season_id = a.season_id
JOIN crop cr        ON cr.crop_id  = a.crop_id
ORDER BY s.start_date, p.plot_code;

-- @Q1d REQUIRED (an event that splits and merges at the same time)
WITH RECURSIVE anc(plot_id, weight, fwd_w, depth) AS (
    SELECT plot_id, 1.0, 1.0, 0 FROM plot WHERE plot_code = 'M1'
    UNION ALL
    SELECT l.parent_plot_id,
           anc.weight * l.area_m2_transferred * 1.0 / c.area_m2,     -- part of M1 that came from there
           anc.fwd_w  * l.area_m2_transferred * 1.0 / par.area_m2,   -- part of that source now in M1
           anc.depth + 1
    FROM anc
    JOIN plot_lineage l ON l.child_plot_id = anc.plot_id
    JOIN plot c         ON c.plot_id       = anc.plot_id
    JOIN plot par       ON par.plot_id     = l.parent_plot_id
),
land AS (
    SELECT plot_id, SUM(weight) AS share_of_plot, SUM(fwd_w) AS share_of_source, MIN(depth) AS generations_back
    FROM anc GROUP BY plot_id
)
SELECT s.season_name, p.plot_code AS grown_on_plot, land.generations_back,
       ROUND(land.share_of_plot, 3) AS share_of_plot, cr.crop_name,
       a.yield_kg AS yield_whole_source_kg,
       ROUND(land.share_of_source, 3) AS share_of_source,
       CAST(ROUND(a.yield_kg * land.share_of_source) AS INTEGER) AS yield_for_this_land_kg
FROM land
JOIN plot p         ON p.plot_id   = land.plot_id
JOIN actual_crop a  ON a.plot_id   = land.plot_id
JOIN season s       ON s.season_id = a.season_id
JOIN crop cr        ON cr.crop_id  = a.crop_id
ORDER BY s.start_date, p.plot_code;

-- @Q2a REQUIRED. Plots irrigated from canal 'Nasr Canal' in ISO week 21 of 2026.
SELECT t.turn_day, p.plot_code, t.hours_allotted
FROM irrigation_turn t
JOIN canal c ON c.canal_id = t.canal_id
JOIN plot p  ON p.plot_id  = t.plot_id
WHERE c.canal_name = 'Nasr Canal' AND t.iso_year = 2026 AND t.iso_week = 21
ORDER BY t.turn_day;

-- @Q2b REQUIRED (second example: a plot that is also served by another canal that week)
SELECT t.turn_day, p.plot_code, t.hours_allotted
FROM irrigation_turn t
JOIN canal c ON c.canal_id = t.canal_id
JOIN plot p  ON p.plot_id  = t.plot_id
WHERE c.canal_name = 'Salam Canal' AND t.iso_year = 2026 AND t.iso_week = 21
ORDER BY t.turn_day;

-- @Q2c REQUIRED (third example: a canal with no turns that week returns no rows)
SELECT t.turn_day, p.plot_code, t.hours_allotted
FROM irrigation_turn t
JOIN canal c ON c.canal_id = t.canal_id
JOIN plot p  ON p.plot_id  = t.plot_id
WHERE c.canal_name = 'Tawfiqia Branch' AND t.iso_year = 2026 AND t.iso_week = 21
ORDER BY t.turn_day;

-- @Q3 REQUIRED. Farmers who rented two (or more) plots from the same owner in the same season.
SELECT s.season_name, f.full_name AS farmer, o.full_name AS owner,
       COUNT(DISTINCT t.plot_id) AS plots_rented,
       GROUP_CONCAT(DISTINCT p.plot_code) AS plots
FROM tenancy t
JOIN season s    ON s.season_id = t.season_id
JOIN plot p      ON p.plot_id   = t.plot_id
JOIN ownership w ON w.plot_id   = t.plot_id
                AND w.start_date <= s.start_date
                AND (w.end_date IS NULL OR w.end_date >= s.start_date)
JOIN person f    ON f.person_id = t.tenant_id
JOIN person o    ON o.person_id = w.person_id
WHERE t.tenant_id <> w.person_id            -- renting from yourself is not renting
GROUP BY s.season_id, t.tenant_id, w.person_id
HAVING COUNT(DISTINCT t.plot_id) >= 2
ORDER BY s.start_date, farmer;

-- @Q4 People who are both owner and tenant (one person, two roles)
SELECT p.full_name,
       (SELECT COUNT(DISTINCT plot_id) FROM ownership o WHERE o.person_id = p.person_id) AS plots_owned,
       (SELECT COUNT(*) FROM tenancy t WHERE t.tenant_id = p.person_id)                  AS seasons_rented
FROM person p
WHERE EXISTS (SELECT 1 FROM ownership o WHERE o.person_id = p.person_id)
  AND EXISTS (SELECT 1 FROM tenancy   t WHERE t.tenant_id = p.person_id);

-- @Q5 Yield per crop: total kg, total area harvested, kg per m2 (failed crops excluded)
SELECT cr.crop_name, COUNT(*) AS harvests, SUM(a.yield_kg) AS total_kg,
       SUM(p.area_m2) AS area_m2, ROUND(SUM(a.yield_kg) * 1.0 / SUM(p.area_m2), 2) AS kg_per_m2
FROM actual_crop a
JOIN crop cr ON cr.crop_id = a.crop_id
JOIN plot p  ON p.plot_id  = a.plot_id
WHERE a.yield_kg IS NOT NULL
GROUP BY cr.crop_id
ORDER BY kg_per_m2 DESC;

-- @Q6 Plan versus reality: plots where the actual crop differs from the plan, or nothing was planted
SELECT s.season_name, p.plot_code, pc.crop_name AS planned,
       COALESCE(ac.crop_name, '(nothing planted)') AS actual
FROM crop_plan cp
JOIN plot p   ON p.plot_id   = cp.plot_id
JOIN season s ON s.season_id = cp.season_id
JOIN crop pc  ON pc.crop_id  = cp.crop_id
LEFT JOIN actual_crop a ON a.plot_id = cp.plot_id AND a.season_id = cp.season_id
LEFT JOIN crop ac       ON ac.crop_id = a.crop_id
WHERE a.crop_id IS NULL OR a.crop_id <> cp.crop_id
ORDER BY s.start_date, p.plot_code;

-- @Q7 Recall-style trace: which CURRENT plots contain land that received lot LOT-S3-1, and how much of it?
-- Walk back from each current plot; stop at a treated plot (all of its land was treated).
WITH RECURSIVE treated(plot_id) AS (
    SELECT DISTINCT a.plot_id FROM input_application a JOIN input_lot l ON l.lot_id = a.lot_id
    WHERE l.lot_code = 'LOT-S3-1'
),
back(current_id, plot_id, weight) AS (
    SELECT plot_id, plot_id, 1.0 FROM plot WHERE closed_on IS NULL
    UNION ALL
    SELECT b.current_id, g.parent_plot_id, b.weight * g.area_m2_transferred / c.area_m2 * 1.0
    FROM back b
    JOIN plot_lineage g ON g.child_plot_id = b.plot_id
    JOIN plot c         ON c.plot_id = b.plot_id
    WHERE b.plot_id NOT IN (SELECT plot_id FROM treated)
)
SELECT p.plot_code AS current_plot, p.area_m2,
       CAST(ROUND(SUM(b.weight) * p.area_m2) AS INTEGER) AS affected_m2
FROM back b JOIN plot p ON p.plot_id = b.current_id
WHERE b.plot_id IN (SELECT plot_id FROM treated)
GROUP BY p.plot_id
ORDER BY p.plot_code;

-- @Q8 Soil alerts: current plots whose latest sample has pH above 8.0 or salinity above 3.0 dS/m
SELECT p.plot_code, ss.sampled_on, ss.ph, ss.salinity_ds_m
FROM soil_sample ss JOIN plot p ON p.plot_id = ss.plot_id
WHERE p.closed_on IS NULL
  AND ss.sampled_on = (SELECT MAX(x.sampled_on) FROM soil_sample x WHERE x.plot_id = ss.plot_id)
  AND (ss.ph > 8.0 OR ss.salinity_ds_m > 3.0)
ORDER BY p.plot_code;

-- @Q9 Soil history of the land that is now plot A1b1 (samples taken before the splits count)
WITH RECURSIVE anc(plot_id) AS (
    SELECT plot_id FROM plot WHERE plot_code = 'A1b1'
    UNION
    SELECT l.parent_plot_id FROM anc JOIN plot_lineage l ON l.child_plot_id = anc.plot_id
)
SELECT ss.sampled_on, p.plot_code AS sampled_plot, ss.ph, ss.salinity_ds_m, ss.organic_matter_pct
FROM anc JOIN soil_sample ss ON ss.plot_id = anc.plot_id JOIN plot p ON p.plot_id = ss.plot_id
ORDER BY ss.sampled_on;

-- @Q10 Plots served by more than one canal in the same week
SELECT p.plot_code, t.iso_year, t.iso_week, COUNT(DISTINCT t.canal_id) AS canals,
       GROUP_CONCAT(c.canal_name, ' + ') AS canal_names
FROM irrigation_turn t JOIN plot p ON p.plot_id = t.plot_id JOIN canal c ON c.canal_id = t.canal_id
GROUP BY t.plot_id, t.iso_year, t.iso_week
HAVING COUNT(DISTINCT t.canal_id) > 1;

-- @Q11 Plots that exist in a season but have no recorded crop (fallow or missing data)
SELECT v.season_name, v.plot_code
FROM v_plot_season v
LEFT JOIN actual_crop a ON a.plot_id = v.plot_id AND a.season_id = v.season_id
WHERE a.plot_id IS NULL
ORDER BY v.season_id, v.plot_code;

-- @Q12 Rent income per owner per season (co-owners split the rent by their share)
SELECT s.season_name, o.full_name AS owner,
       ROUND(SUM(t.rent_egp * w.share_pct / 100.0)) AS rent_income_egp
FROM tenancy t
JOIN season s    ON s.season_id = t.season_id
JOIN ownership w ON w.plot_id = t.plot_id AND w.start_date <= s.start_date
                AND (w.end_date IS NULL OR w.end_date >= s.start_date)
JOIN person o    ON o.person_id = w.person_id
GROUP BY s.season_id, w.person_id
ORDER BY s.start_date, rent_income_egp DESC;

-- @Q13 The full history of the exact piece of land now called A1b1: owners, tenants, crops, inputs, water, soil
SELECT happened_on, on_plot, kind, detail
FROM v_land_history
WHERE plot_code = 'A1b1'
ORDER BY happened_on, kind, detail;

-- @Q14 Canals that have no irrigation turn at all
SELECT c.canal_name, c.max_flow_l_s
FROM canal c
WHERE NOT EXISTS (SELECT 1 FROM irrigation_turn t WHERE t.canal_id = c.canal_id);
