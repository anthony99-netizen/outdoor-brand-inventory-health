"""Recalculate the workbook in LibreOffice and check its formulas give the same answers as analysis.sql.
Needs LibreOffice (soffice) on PATH. Run after build_excel.py and analyze.py."""
import subprocess
import tempfile
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", tmp, "excel/inventory_health.xlsx"],
                   check=True, capture_output=True)
    wb = load_workbook(Path(tmp) / "inventory_health.xlsx", data_only=True)

rows = list(wb["Quarterly"].iter_rows(min_row=2, values_only=True))
excel = pd.DataFrame(rows, columns=[c.value for c in wb["Quarterly"][1]]).replace("", None)
sql = pd.read_csv("data/metrics.csv")
for xl_col, sql_col in [("Gross margin", "gross_margin"), ("Days of inventory", "days_inventory"),
                        ("Days of inventory (trailing 4Q)", "days_inventory_ttm"),
                        ("Inventory minus sales growth", "inventory_minus_sales_growth")]:
    a, b = pd.to_numeric(excel[xl_col]), sql[sql_col]
    assert (a.isna() == b.isna()).all(), f"{xl_col}: blanks differ"
    assert ((a - b).abs().fillna(0) < 1e-3).all(), f"{xl_col}: values differ"

f = wb["Findings"]
summary = pd.read_csv("data/summary.csv").set_index("ticker")
for r in f.iter_rows(min_row=4, values_only=True):
    s = summary.loc[r[0]]
    assert (round(r[2]), round(r[3]), round(r[4])) == (s.baseline_days, s.peak_days, s.latest_days), r
print(f"excel ok: {len(rows)} rows and {len(summary)} brand findings match the SQL")
