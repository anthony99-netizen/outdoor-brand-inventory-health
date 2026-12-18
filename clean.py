"""Turn raw SEC facts into one clean row per brand per quarter.

Cleaning problems this script solves (each one is explained in the README):
1. The same number is reported many times (this year's 10-Q, next year's 10-Q,
   the 10-K). Keep the most recently filed copy, which includes restatements.
2. Tag names changed over time (SalesRevenueNet became RevenueFromContract...).
   Use the preferred tag when a company reported both for the same period.
3. 10-Ks report the full year, not the fourth quarter. Q4 = full year minus
   the first nine months.
4. Fiscal years differ (VF and Deckers end in March, YETI and Wolverine use
   52/53-week years). Label every quarter by the calendar quarter it mostly
   falls in, so brands line up.
5. A strange gross margin (more than 12 points from the brand's usual) built
   from restated numbers is a math error, not business. VF Jan-Mar 2019 mixes
   numbers from before and after the Kontoor jeans spin-off, so its ratios are
   blanked and the reason goes in data_note. A strange margin with no
   restatement is real (YETI Oct-Dec 2022, its cooler recall quarter) and is kept.
Output: data/quarterly.csv (clean inputs only; analysis.sql does the math)
"""
import pandas as pd

FIRST_QUARTER_END = "2019-01-01"  # pre-COVID baseline through today
FORMS = {"10-Q", "10-K", "10-K/A", "10-QT"}  # audited or reviewed filings only
NAMES = {"VFC": "VF Corp", "COLM": "Columbia", "DECK": "Deckers", "CROX": "Crocs", "YETI": "YETI", "WWW": "Wolverine"}


def latest_facts(raw):
    raw = raw[raw.form.isin(FORMS)].copy()
    key = ["ticker", "measure", "start", "end"]
    # restated = later filings changed this number by more than 2%
    # (compared within one tag: a company can tag a side number with a sibling tag)
    spread = raw.groupby(key + ["tag"], dropna=False).value.agg(["min", "max"])
    restated = ((spread["max"] - spread["min"]) > 0.02 * spread["max"].abs()).rename("restated").reset_index()
    raw = raw.sort_values(["filed", "tag_priority"], ascending=[False, True]).drop_duplicates(key)
    return raw.merge(restated, on=key + ["tag"], how="left")


def quarterly_flows(facts):
    """Revenue and COGS for every fiscal quarter, deriving Q4 from the annual number."""
    f = facts[facts.measure.isin(["revenue", "cogs"])].copy()
    f["start"], f["end"] = pd.to_datetime(f.start), pd.to_datetime(f.end)
    f["days"] = (f.end - f.start).dt.days + 1
    quarters = f[f.days.between(80, 105)]
    years = f[f.days.between(350, 380)]
    nine_months = f[f.days.between(260, 290)]

    q4 = years.merge(nine_months, on=["ticker", "measure", "start"], suffixes=("", "_9m"))
    q4 = q4[(q4.end - q4.end_9m).dt.days.between(80, 105)]
    q4 = q4.assign(start=q4.end_9m + pd.Timedelta(days=1), value=q4.value - q4.value_9m,
                   restated=q4.restated | q4.restated_9m)
    q4 = q4.assign(days=(q4.end - q4.start).dt.days + 1)[quarters.columns]

    out = pd.concat([quarters, q4])
    out = out.drop_duplicates(["ticker", "measure", "end"])  # a reported quarter beats a derived one
    wide = out.pivot(index=["ticker", "start", "end", "days"], columns="measure", values="value").reset_index()
    restated = out.groupby(["ticker", "end"]).restated.any().reset_index()
    return wide.merge(restated, on=["ticker", "end"])


def inventory(facts):
    inv = facts[facts.measure == "inventory"][["ticker", "end", "value"]].rename(columns={"value": "inventory"})
    return inv.assign(end=pd.to_datetime(inv.end)).drop_duplicates(["ticker", "end"])


def main():
    facts = latest_facts(pd.read_csv("data/raw_facts.csv"))
    q = quarterly_flows(facts)
    inv = inventory(facts).sort_values("end")

    q = q.sort_values("end")
    q = pd.merge_asof(q, inv, on="end", by="ticker", tolerance=pd.Timedelta(days=3))
    opening = inv.rename(columns={"end": "open_date", "inventory": "opening_inventory"})
    q["open_date"] = q.start - pd.Timedelta(days=1)
    q = pd.merge_asof(q.sort_values("open_date"), opening, on="open_date", by="ticker",
                      tolerance=pd.Timedelta(days=7)).drop(columns="open_date")

    q = q[q.end >= FIRST_QUARTER_END].sort_values(["ticker", "end"]).reset_index(drop=True)
    q["quarter"] = (q.end - pd.Timedelta(days=15)).dt.to_period("Q").astype(str)
    # The margin is only used here to spot broken quarters; the real metrics are in analysis.sql
    margin = 1 - q.cogs / q.revenue
    odd = (margin - margin.groupby(q.ticker).transform("median")).abs() > 0.12
    broken = odd & q.restated
    q["data_note"] = ""
    q.loc[broken, "data_note"] = "Revenue and cost come from filings before and after a restatement; blanked"
    q.loc[broken, ["revenue", "cogs"]] = float("nan")
    q["brand"] = q.ticker.map(NAMES)

    cols = ["ticker", "brand", "quarter", "start", "end", "days", "revenue", "cogs", "opening_inventory", "inventory",
            "data_note"]
    q = q[cols]
    q.to_csv("data/quarterly.csv", index=False, float_format="%.0f", date_format="%Y-%m-%d")
    print(f"Saved {len(q)} brand-quarters, {q.quarter.min()} to {q.quarter.max()}")


if __name__ == "__main__":
    main()
