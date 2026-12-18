# Outdoor brand inventory health

**Question:** Which public outdoor and footwear brands carry too much inventory, and who recovered fastest from the 2022 overstock?

**Answer (through the quarter ending Sep 2026):** All six brands got caught by the 2022 overstock. Deckers came out best and now holds 25% fewer days of inventory than before COVID. Crocs runs the leanest shelves of the group and never really bloated. VF Corp is still 42% above its pre-COVID level, and YETI and Columbia are now growing inventory faster than sales again, which is the early warning sign.

Built from the real 10-K and 10-Q filings of six companies, pulled straight from the SEC. 186 brand-quarters, 2019 to 2026, 14 data checks, refreshed automatically every quarter. Python loads and cleans the data, SQL does the math, and the results come as a Power BI report and an Excel workbook with live formulas.

![Days of inventory by brand](docs/days_of_inventory.png)

## Findings

| Brand | Days of inventory, 2019 | Peak (quarter) | Now (Q3 2026) | Now vs 2019 | Gross margin now |
|---|---|---|---|---|---|
| VF Corp (The North Face, Vans, Timberland) | 107 | 182 (2023 Q2) | 152 | +42% | 55.9% |
| Columbia (Columbia, Sorel, Mountain Hardwear) | 155 | 213 (2023 Q2) | 171 | +10% | 52.1% |
| YETI | 154 | 205 (2022 Q3) | 157 | +2% | 59.6% |
| Crocs (Crocs, HEYDUDE) | 87 | 106 (2020 Q3) | 86 | -1% | 59.4% |
| Wolverine (Merrell, Saucony) | 105 | 173 (2023 Q2) | 99 | -5% | 49.0% |
| Deckers (HOKA, UGG, Teva) | 147 | 153 (2022 Q4) | 111 | -25% | 58.9% |

Days of inventory and gross margin use the trailing four quarters so seasons (like Columbia stocking up every summer for fall) don't hide the trend. Full table: [data/summary.csv](data/summary.csv), produced by the `summary` query in [analysis.sql](analysis.sql).

1. **The 2022 overstock hit everyone.** Every brand had a 2022 quarter where inventory grew 56 to 106 points faster than sales. VF's inventory doubled in one year, from $1.29B (Dec 2021) to $2.59B (Dec 2022). Supply chains that were late in 2021 all delivered at once, just as demand cooled.
2. **Deckers recovered fastest.** It was back near its normal level by early 2023 and kept going down to 111 days while sales kept growing.
3. **Crocs runs lean by design.** About 86 days, the lowest of the group in almost every quarter. Part of its 2022 jump was buying HEYDUDE, not overstock.
4. **VF is still heavy.** 152 days against 107 before COVID. In the latest quarter its inventory grew 6.9% while sales fell 3.8%.
5. **Watch list right now:** YETI (inventory +21.7% vs sales +4.4% year over year) and Columbia (+11.1% vs +2.0%). One quarter is not a trend, but it's the same signal that showed up in early 2022.

![Inventory growth minus sales growth](docs/inventory_vs_sales.png)

## What a planner would do with this

- Ask why YETI and Columbia stock is growing: planned (new products, earlier receipts for a tariff change) or unsold goods.
- Use Crocs and Deckers as the benchmark for what lean looks like in footwear, and VF as the case study of what slow recovery costs (markdowns, cash tied up in warehouses).
- Track the orange bars each quarter. Two quarters in a row above +20 points is the trigger to slow orders.

## How the data was cleaned

The SEC's raw numbers are not ready to use. These are the problems and the fix for each, all in [clean.py](clean.py).

| Problem | Example | Fix |
|---|---|---|
| The same number is filed many times | Crocs' Q1 2022 revenue appears in the 2022 10-Q and again in the 2023 10-Q | Keep the most recently filed copy, which includes any restatement |
| Tag names changed over the years | `SalesRevenueNet` became `RevenueFromContractWithCustomer...` in 2018 | A list of tag names per measure, in order of preference |
| A side number under a main tag | One YETI 10-K put a $58.6M line under the cost-of-goods tag that normally holds the full $832M | Restatements are compared within one tag, and the latest filing wins |
| 10-Ks report the year, not the fourth quarter | Q4 is never reported on its own | Q4 = full year minus the first nine months |
| Fiscal years differ | VF and Deckers end in March, YETI and Wolverine use 52/53-week years | Every quarter is labeled by the calendar quarter it mostly falls in |
| Restatements after spin-offs | VF Jan to Mar 2019 mixes numbers from before and after the Kontoor jeans spin-off (73% margin) | An odd margin built from restated numbers is blanked and explained in `data_note`. An odd margin with no restatement is real and kept (YETI Q4 2022, the quarter it booked its cooler recall). |

[checks.py](checks.py) then runs 14 checks, including that every brand has every quarter, margins and days are in sensible ranges, 2024 revenue matches the 10-K totals for Crocs ($4.10B), YETI ($1.83B) and Columbia ($3.37B), and the SQL agrees with an independent pandas recalculation.

## Tools, and why each one

| Step | Tool | Why this tool |
|---|---|---|
| Pull and clean the filings | Python (pandas) | The SEC API, restatements and fiscal calendars need real code. This is the part a data engineer or a script does at most companies. |
| All the metrics | SQL ([analysis.sql](analysis.sql)) | Days of inventory, turns, year-over-year growth and the findings table use CTEs and window functions (`LAG`, `SUM OVER`, `ROW_NUMBER`). Written in standard SQL so it moves to SQL Server, Postgres or Snowflake. |
| Dashboard | Power BI ([powerbi/](powerbi/)) | Two pages, Overview and Warning signs, with a brand filter. Reads the SQL results straight from this repo. |
| Check-the-math workbook | Excel ([excel/inventory_health.xlsx](excel/inventory_health.xlsx)) | Every ratio is a live formula (`AVERAGEIFS`, `MAXIFS`, trailing sums), so a finance or planning person can trace any number. [check_excel.py](check_excel.py) recalculates it and confirms all 186 rows match the SQL. |
| Charts for this page | Python (matplotlib) | Static images that show on GitHub |

## Limits

- Numbers are total company. They mix wholesale, stores and online, and all brands in each company.
- Brand lineups changed. VF sold Supreme and Dickies, Wolverine sold Sperry and Keds, and Crocs bought HEYDUDE. Older quarters keep the lineup the company reported at the time unless it restated them.
- Days of inventory = average inventory ÷ cost of goods sold × days. Cost of goods includes things like freight, which differ by company.

## Open the Power BI report

1. Download this repo as a zip (green Code button > Download ZIP) and unzip it.
2. Open `powerbi/BrandInventoryHealth.pbip` in Power BI Desktop.
3. Click Refresh. The report reads `data/metrics.csv` and `data/summary.csv` from this repo's main branch, so it always shows the latest quarter.

## Run it

```
pip install -r requirements.txt
export SEC_CONTACT_EMAIL=you@yourmail.com   # SEC requires a contact email
python get_data.py && python clean.py && python analyze.py && python build_excel.py && python checks.py
python check_excel.py   # optional, needs LibreOffice
```

| File | What it does |
|---|---|
| [get_data.py](get_data.py) | Downloads the filings data for the six brands from the SEC EDGAR API into `data/raw_facts.csv` |
| [clean.py](clean.py) | Builds one clean row per brand per quarter in `data/quarterly.csv` |
| [analysis.sql](analysis.sql) | The metrics and the findings table |
| [analyze.py](analyze.py) | Runs analysis.sql, saves `data/metrics.csv` and `data/summary.csv`, draws the two charts |
| [build_excel.py](build_excel.py) | Writes the Excel workbook with live formulas |
| [checks.py](checks.py) | 14 data checks. Any failure stops the pipeline. |
| [check_excel.py](check_excel.py) | Recalculates the workbook and confirms it matches the SQL |
| [.github/workflows/quarterly-refresh.yml](.github/workflows/quarterly-refresh.yml) | Runs it all on the 15th of Feb, May, Aug and Nov and commits the new quarter |

Source: [SEC EDGAR XBRL company facts API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces). Public data, free to reuse.
