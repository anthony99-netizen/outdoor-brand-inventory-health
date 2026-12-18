"""Excel version of the analysis, with live formulas so anyone can check the math.

Sheet "Quarterly" holds the clean data plus formula columns; sheet "Findings" summarizes each brand.
Output: excel/inventory_health.xlsx. check_excel.py recalculates it and compares to the SQL results.
"""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

q = pd.read_csv("data/quarterly.csv")
wb = Workbook()
ws = wb.active
ws.title = "Quarterly"
head = ["Ticker", "Brand", "Quarter", "Quarter end", "Days", "Revenue", "Cost of goods", "Opening inventory",
        "Inventory", "Gross margin", "Days of inventory", "Days of inventory (trailing 4Q)", "Revenue growth YoY",
        "Inventory growth YoY", "Inventory minus sales growth", "Note"]
ws.append(head)
for i, r in enumerate(q.itertuples(index=False)):
    n = i + 2  # Excel row
    same3 = i >= 3 and q.ticker[i - 3] == r.ticker  # 4 quarters of this brand end here
    same4 = i >= 4 and q.ticker[i - 4] == r.ticker  # same quarter last year exists
    ws.append([
        r.ticker, r.brand, r.quarter, r.end, r.days,
        None if pd.isna(r.revenue) else r.revenue, None if pd.isna(r.cogs) else r.cogs,
        r.opening_inventory, r.inventory,
        f'=IF(F{n}="","",1-G{n}/F{n})',
        f'=IF(G{n}="","",(H{n}+I{n})/2/G{n}*E{n})',
        f'=IF(COUNT(G{n-3}:G{n})=4,AVERAGE(I{n-3}:I{n})/SUM(G{n-3}:G{n})*365,"")' if same3 else "",
        f'=IFERROR(F{n}/F{n-4}-1,"")' if same4 else "",
        f"=I{n}/I{n-4}-1" if same4 else "",
        f'=IF(OR(M{n}="",N{n}=""),"",N{n}-M{n})' if same4 else "",
        "" if pd.isna(r.data_note) else r.data_note,
    ])
last = len(q) + 1
for col, fmt in [("F", "#,##0"), ("G", "#,##0"), ("H", "#,##0"), ("I", "#,##0"), ("J", "0.0%"), ("K", "0"),
                 ("L", "0"), ("M", "0.0%"), ("N", "0.0%"), ("O", "0.0%")]:
    for cell in ws[f"{col}2:{col}{last}"]:
        cell[0].number_format = fmt

# Findings: one row per brand, all formulas over the Quarterly sheet
fs = wb.create_sheet("Findings")
fs.append(["Latest quarter", f"=INDEX(Quarterly!C:C,{last})"])
fs.append([])
fs.append(["Ticker", "Brand", "Days of inventory, 2019", "Peak", "Latest", "Latest vs 2019",
           "Inventory minus sales growth, latest quarter"])
L, A, C, O = (f"Quarterly!{c}$2:{c}${last}" for c in "LACO")
for i, (t, b) in enumerate(q[["ticker", "brand"]].drop_duplicates().itertuples(index=False)):
    n = i + 4
    fs.append([
        t, b,
        # First full trailing year: 2019 Q4, or 2020 Q1 when 2019 has a blank quarter (VF)
        f'=IFERROR(AVERAGEIFS({L},{A},A{n},{C},"2019Q4"),AVERAGEIFS({L},{A},A{n},{C},"2020Q1"))',
        f"=_xlfn.MAXIFS({L},{A},A{n})",
        f"=AVERAGEIFS({L},{A},A{n},{C},$B$1)",
        f"=E{n}/C{n}-1",
        f"=AVERAGEIFS({O},{A},A{n},{C},$B$1)",
    ])
    for col, fmt in [("C", "0"), ("D", "0"), ("E", "0"), ("F", "0%"), ("G", "0.0%")]:
        fs[f"{col}{n}"].number_format = fmt

for sheet in (ws, fs):
    for cell in sheet[1 if sheet is ws else 3]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2F5D8A")
    for c in range(1, sheet.max_column + 1):
        sheet.column_dimensions[get_column_letter(c)].width = 16
ws.freeze_panes = "D2"
wb.move_sheet("Findings", offset=-1)
wb.active = 0
Path("excel").mkdir(exist_ok=True)
wb.save("excel/inventory_health.xlsx")
print("wrote excel/inventory_health.xlsx")
