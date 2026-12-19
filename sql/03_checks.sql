-- 03_checks.sql : data-quality checks. Every check must return ZERO rows.
-- They cover rules that keys, CHECKs and triggers cannot enforce at insert time
-- (they need the whole data set, e.g. "areas add up").
-- The runner splits this file at the "-- @CHECK" markers.

-- @CHECK C1 every parent plot is fully used: sum of transferred area = parent area
SELECT p.plot_code, p.area_m2, SUM(l.area_m2_transferred) AS transferred
FROM plot p JOIN plot_lineage l ON l.parent_plot_id = p.plot_id
GROUP BY p.plot_id HAVING SUM(l.area_m2_transferred) <> p.area_m2;

-- @CHECK C2 every child plot is fully explained: inbound transferred area = child area
SELECT p.plot_code, p.area_m2, SUM(l.area_m2_transferred) AS inbound
FROM plot p JOIN plot_lineage l ON l.child_plot_id = p.plot_id
GROUP BY p.plot_id HAVING SUM(l.area_m2_transferred) <> p.area_m2;

-- @CHECK C3 a parent plot is closed on the event date; a child plot is registered on it
SELECT 'parent ' || p.plot_code AS problem, p.closed_on, e.event_date
FROM plot_lineage l JOIN plot p ON p.plot_id = l.parent_plot_id JOIN land_event e USING (event_id)
WHERE p.closed_on IS NOT e.event_date
UNION ALL
SELECT 'child ' || p.plot_code, p.registered_on, e.event_date
FROM plot_lineage l JOIN plot p ON p.plot_id = l.child_plot_id JOIN land_event e USING (event_id)
WHERE p.registered_on <> e.event_date;

-- @CHECK C4 every closed plot is the parent in some land event
SELECT p.plot_code FROM plot p
WHERE p.closed_on IS NOT NULL
  AND NOT EXISTS (SELECT 1 FROM plot_lineage l WHERE l.parent_plot_id = p.plot_id);

-- @CHECK C5 every plot created by an event has an owner from its registration date
SELECT p.plot_code FROM plot p
WHERE NOT EXISTS (SELECT 1 FROM ownership o
                  WHERE o.plot_id = p.plot_id AND o.start_date = p.registered_on);

-- @CHECK C6 owners' shares add up to 100% on every date an ownership row starts
SELECT p.plot_code, d.start_date, SUM(o.share_pct) AS total_share
FROM (SELECT DISTINCT plot_id, start_date FROM ownership) d
JOIN plot p ON p.plot_id = d.plot_id
JOIN ownership o ON o.plot_id = d.plot_id
 AND o.start_date <= d.start_date AND COALESCE(o.end_date, '9999-12-31') >= d.start_date
GROUP BY d.plot_id, d.start_date HAVING SUM(o.share_pct) <> 100;

-- @CHECK C7 no gap in ownership: a plot has an owner on its first day and on the day before it closes
SELECT p.plot_code, 'no owner on ' || x.day AS problem
FROM plot p
JOIN (SELECT plot_id, registered_on AS day FROM plot
      UNION ALL SELECT plot_id, date(closed_on, '-1 day') FROM plot WHERE closed_on IS NOT NULL) x USING (plot_id)
WHERE NOT EXISTS (SELECT 1 FROM ownership o
                  WHERE o.plot_id = p.plot_id AND o.start_date <= x.day
                    AND COALESCE(o.end_date, '9999-12-31') >= x.day);

-- @CHECK C8 every actual crop is sown inside its own season (a sowing date outside the season means the wrong season_id)
-- Plans with no actual crop (fallow land) are not an error: Q6 and Q11 report them.
SELECT p.plot_code, s.season_name, a.sown_on, s.start_date, s.end_date
FROM actual_crop a JOIN plot p USING (plot_id) JOIN season s USING (season_id)
WHERE a.sown_on < s.start_date OR a.sown_on > s.end_date;

-- @CHECK C9 crop plans exist for every plot-season (no plot-season without a plan)
SELECT v.plot_code, v.season_name FROM v_plot_season v
WHERE NOT EXISTS (SELECT 1 FROM crop_plan cp WHERE cp.plot_id = v.plot_id AND cp.season_id = v.season_id);

-- @CHECK C10 inputs are applied after the lot was received
SELECT p.plot_code, l.lot_code, a.applied_on, l.received_on
FROM input_application a JOIN input_lot l USING (lot_id) JOIN plot p USING (plot_id)
WHERE a.applied_on < l.received_on;

-- @CHECK C11 a plot is only irrigated, sampled or treated while it exists
-- (week_monday = Monday of ISO week 1 [the week containing 4 January] + (week-1) weeks)
WITH turn AS (
    SELECT t.plot_id, t.iso_year || '-W' || t.iso_week AS wk,
           date(t.iso_year || '-01-04',
                '-' || ((CAST(strftime('%w', t.iso_year || '-01-04') AS INTEGER) + 6) % 7) || ' days',
                '+' || ((t.iso_week - 1) * 7) || ' days') AS week_monday
    FROM irrigation_turn t)
SELECT 'irrigation ' || p.plot_code AS problem, turn.wk AS detail
FROM turn JOIN plot p USING (plot_id)
WHERE turn.week_monday < p.registered_on
   OR (p.closed_on IS NOT NULL AND turn.week_monday >= p.closed_on)
UNION ALL
SELECT 'soil ' || p.plot_code, s.sampled_on
FROM soil_sample s JOIN plot p USING (plot_id)
WHERE s.sampled_on < p.registered_on OR (p.closed_on IS NOT NULL AND s.sampled_on >= p.closed_on)
UNION ALL
SELECT 'application ' || p.plot_code, a.applied_on
FROM input_application a JOIN plot p USING (plot_id)
WHERE a.applied_on < p.registered_on OR (p.closed_on IS NOT NULL AND a.applied_on >= p.closed_on);

-- @CHECK C12 every tenancy, plan and actual crop is for a plot that exists in that season
-- (the triggers guard these rows, but a later change of plot or season dates would not)
SELECT x.kind, p.plot_code, s.season_name
FROM (SELECT 'tenancy' AS kind, plot_id, season_id FROM tenancy
      UNION ALL SELECT 'crop plan', plot_id, season_id FROM crop_plan
      UNION ALL SELECT 'actual crop', plot_id, season_id FROM actual_crop) x
JOIN plot p USING (plot_id) JOIN season s USING (season_id)
WHERE NOT EXISTS (SELECT 1 FROM v_plot_season v WHERE v.plot_id = x.plot_id AND v.season_id = x.season_id);
