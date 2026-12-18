"""Run analysis.sql on the clean table, save the results, and draw the charts.

Outputs: data/metrics.csv, data/summary.csv, docs/days_of_inventory.png, docs/inventory_vs_sales.png
"""
import matplotlib

matplotlib.use("Agg")
import re
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

NAMES = {"VFC": "VF Corp", "COLM": "Columbia", "DECK": "Deckers", "CROX": "Crocs", "YETI": "YETI", "WWW": "Wolverine"}
BLUE, ORANGE, GRAY, INK, MUTED = "#257de0", "#f47230", "#c8c8c8", "#191919", "#666666"


def run_sql():
    """Load the clean table into SQLite and run each named query in analysis.sql."""
    db = sqlite3.connect(":memory:")
    pd.read_csv("data/quarterly.csv").to_sql("quarterly", db, index=False)
    results = {}
    for name, query in re.findall(r"-- name: (\w+)\n(.*?);", Path("analysis.sql").read_text(), re.S):
        results[name] = pd.read_sql(query, db)
        results[name].to_sql(name, db, index=False)  # later queries can use earlier results
    return results


def small_multiples(q, column, title, subtitle, path, bars=False):
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.5), sharex=True, sharey=True)
    for ax, (t, name) in zip(axes.flat, NAMES.items()):
        d = q[q.ticker == t]
        if bars:
            vals = d[column] * 100
            ax.bar(d.end, vals, width=70, color=[ORANGE if v > 0 else BLUE for v in vals])
            ax.axhline(0, color=MUTED, lw=0.8)
        else:
            for other in NAMES:
                if other != t:
                    o = q[q.ticker == other]
                    ax.plot(o.end, o[column], color=GRAY, lw=1)
            ax.plot(d.end, d[column], color=BLUE, lw=2)
            base = d.dropna(subset=[column])[column].iloc[0]
            ax.axhline(base, color=MUTED, lw=0.8, ls="--")
        ax.set_title(name, loc="left", fontsize=11, color=INK)
        ax.grid(axis="y", color="#eeeeee")
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(colors=MUTED, labelsize=9)
    fig.suptitle(title, x=0.01, ha="left", fontsize=14, color=INK)
    fig.text(0.01, 0.925, subtitle, ha="left", fontsize=10, color=MUTED)
    fig.text(0.01, 0.01, "Source: SEC EDGAR 10-K and 10-Q filings. github.com/anthony99-netizen/outdoor-brand-inventory-health",
             fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 0.92))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    results = run_sql()
    q, s = results["metrics"], results["summary"]
    q.to_csv("data/metrics.csv", index=False, float_format="%.4f")
    s.to_csv("data/summary.csv", index=False)
    print(s.to_string(index=False))
    q["end"] = pd.to_datetime(q["end"])
    small_multiples(q, "days_inventory_ttm", "Days of inventory, trailing four quarters",
                    "How many days of sales each brand holds on its shelves. Blue is the brand, gray is the other five, "
                    "dashed is its first full year (2019).",
                    "docs/days_of_inventory.png")
    small_multiples(q, "inventory_minus_sales_growth", "Inventory growth minus sales growth (points, year over year)",
                    "Orange means inventory grew faster than sales, the early sign of overstock. Blue means stock is "
                    "falling faster than sales.",
                    "docs/inventory_vs_sales.png", bars=True)


if __name__ == "__main__":
    main()
