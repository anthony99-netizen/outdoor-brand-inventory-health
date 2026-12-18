"""Data checks. Run after analyze.py; any failure stops the pipeline before anything is published."""
import pandas as pd

q = pd.read_csv("data/metrics.csv")
clean = pd.read_csv("data/quarterly.csv")
ok = q[q.data_note.isna()]
failures = []


def check(name, passed):
    print(("PASS " if passed else "FAIL ") + name)
    if not passed:
        failures.append(name)


check("all 6 brands present", q.ticker.nunique() == 6)
check("one row per brand per quarter", not q.duplicated(["ticker", "quarter"]).any())
periods = q.groupby("ticker").quarter.apply(lambda s: pd.PeriodIndex(s, freq="Q"))
check("no missing quarters inside any brand's history",
      all(len(p) == (p.max() - p.min()).n + 1 for p in periods))
check("every brand reaches the same latest quarter", q.groupby("ticker").quarter.max().nunique() == 1)
check("inventory reported every quarter", clean.inventory.notna().all() and clean.opening_inventory.notna().all())
check("revenue and cost are positive", (ok.revenue > 0).all() and (ok.cogs > 0).all())
check("gross margin between 20% and 80%", ok.gross_margin.between(0.2, 0.8).all())
check("days of inventory between 30 and 400", ok.days_inventory.between(30, 400).all())
check("quarters are 12 to 14 weeks long", clean.days.between(84, 98).all())

# Cross-check: redo the trailing-year days of inventory in pandas, a different tool from the SQL.
# If the two disagree, one of them has a bug.
g = clean.groupby("ticker")
redo = (g.inventory.transform(lambda s: s.rolling(4).mean())
        / g.cogs.transform(lambda s: s.rolling(4).sum()) * 365)
check("SQL and pandas agree on days of inventory", ((redo - q.days_inventory_ttm).abs().fillna(0) < 0.01).all()
      and (redo.isna() == q.days_inventory_ttm.isna()).all())
check("at most 1 blanked quarter per brand", (q.data_note.notna().groupby(q.ticker).sum() <= 1).all())

# Anchor checks: calendar 2024 revenue against the totals in each company's 10-K.
year_2024 = q[q.quarter.str.startswith("2024")].groupby("ticker").revenue.sum() / 1e9
for ticker, billions in {"CROX": 4.10, "YETI": 1.83, "COLM": 3.37}.items():
    check(f"{ticker} 2024 revenue matches 10-K (${billions}B)", abs(year_2024[ticker] / billions - 1) < 0.01)

if failures:
    raise SystemExit(f"{len(failures)} check(s) failed")
print(f"All checks passed on {len(q)} rows")
