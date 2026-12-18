-- All the inventory health math. analyze.py loads data/quarterly.csv into a table
-- called quarterly and runs each query below by its "-- name:" line.
-- Written in standard SQL (CTEs and window functions). It runs in SQLite here and moves to
-- SQL Server, Postgres or Snowflake with little or no change.

-- name: metrics
-- One row per brand per quarter with every ratio. Quarters are in a row with no gaps
-- (checks.py makes sure), so "4 rows back" is always "same quarter last year".
WITH q AS (
  SELECT *,
    -- Trailing four quarters smooths out seasons (Columbia stocks up every summer for fall).
    -- COUNT(cogs) = 4 makes the result blank until four real quarters exist.
    CASE WHEN COUNT(cogs) OVER w4 = 4 THEN SUM(cogs) OVER w4 END AS cogs_ttm,
    CASE WHEN COUNT(revenue) OVER w4 = 4 THEN SUM(revenue) OVER w4 END AS revenue_ttm,
    CASE WHEN COUNT(inventory) OVER w4 = 4 THEN AVG(inventory) OVER w4 END AS inventory_avg_ttm,
    LAG(revenue, 4) OVER (PARTITION BY ticker ORDER BY "end") AS revenue_last_year,
    LAG(inventory, 4) OVER (PARTITION BY ticker ORDER BY "end") AS inventory_last_year
  FROM quarterly
  WINDOW w4 AS (PARTITION BY ticker ORDER BY "end" ROWS BETWEEN 3 PRECEDING AND CURRENT ROW)
)
SELECT ticker, brand, quarter, "end", revenue, cogs, inventory,
  1 - cogs * 1.0 / revenue AS gross_margin,
  -- Days of inventory: average stock over the quarter / cost of goods sold in it x days in it
  (opening_inventory + inventory) / 2.0 / cogs * days AS days_inventory,
  inventory_avg_ttm / cogs_ttm * 365 AS days_inventory_ttm,
  365 / (inventory_avg_ttm / cogs_ttm * 365) AS inventory_turns_ttm,
  1 - cogs_ttm * 1.0 / revenue_ttm AS gross_margin_ttm,
  revenue * 1.0 / revenue_last_year - 1 AS revenue_yoy,
  inventory * 1.0 / inventory_last_year - 1 AS inventory_yoy,
  -- Above zero = inventory growing faster than sales, the early sign of overstock
  (inventory * 1.0 / inventory_last_year) - (revenue * 1.0 / revenue_last_year) AS inventory_minus_sales_growth,
  data_note
FROM q
ORDER BY ticker, "end";

-- name: summary
-- One row per brand: where it started, its worst point, where it is now.
WITH m AS (
  SELECT *,
    ROW_NUMBER() OVER (PARTITION BY ticker ORDER BY CASE WHEN days_inventory_ttm IS NULL THEN 1 ELSE 0 END, "end") AS first_full,
    ROW_NUMBER() OVER (PARTITION BY ticker ORDER BY CASE WHEN days_inventory_ttm IS NULL THEN 1 ELSE 0 END, days_inventory_ttm DESC) AS highest,
    ROW_NUMBER() OVER (PARTITION BY ticker ORDER BY "end" DESC) AS newest
  FROM metrics
),
base AS (  -- first full trailing year: 2019 Q4, or 2020 Q1 for VF whose Q1 2019 is blank
  SELECT ticker, days_inventory_ttm AS baseline_days FROM m WHERE first_full = 1
),
peak AS (
  SELECT ticker, quarter AS peak_quarter, "end" AS peak_end, days_inventory_ttm AS peak_days FROM m WHERE highest = 1
),
latest AS (
  SELECT ticker, brand, quarter AS latest_quarter, days_inventory_ttm AS latest_days,
         gross_margin_ttm AS latest_gross_margin
  FROM m WHERE newest = 1
),
recovered AS (  -- first quarter after the peak back within 10% of the baseline
  SELECT m.ticker, MIN(m.quarter) AS back_near_baseline_in
  FROM m JOIN peak p USING (ticker) JOIN base b USING (ticker)
  WHERE m."end" > p.peak_end AND m.days_inventory_ttm <= b.baseline_days * 1.10
  GROUP BY m.ticker
),
warnings AS (
  SELECT ticker, SUM(CASE WHEN inventory_minus_sales_growth > 0.20 THEN 1 ELSE 0 END) AS warning_quarters,
         MAX(inventory_minus_sales_growth) AS worst_gap
  FROM m GROUP BY ticker
)
SELECT l.brand, l.ticker,
  CAST(ROUND(b.baseline_days) AS INTEGER) AS baseline_days,
  CAST(ROUND(p.peak_days) AS INTEGER) AS peak_days, p.peak_quarter,
  CAST(ROUND(l.latest_days) AS INTEGER) AS latest_days, l.latest_quarter,
  CAST(ROUND((l.latest_days / b.baseline_days - 1) * 100) AS INTEGER) AS latest_vs_baseline_pct,
  COALESCE(r.back_near_baseline_in, 'not yet') AS back_near_baseline_in,
  w.warning_quarters,
  CAST(ROUND(w.worst_gap * 100) AS INTEGER) AS worst_gap_pts,
  ROUND(l.latest_gross_margin * 100, 1) AS latest_gross_margin_pct
FROM latest l
JOIN base b USING (ticker) JOIN peak p USING (ticker) JOIN warnings w USING (ticker)
LEFT JOIN recovered r USING (ticker)
ORDER BY latest_vs_baseline_pct DESC;
