"""Download the raw SEC numbers for six outdoor and footwear brands.

Source: SEC EDGAR XBRL "company facts" API, which holds every number
each company tagged in its 10-K and 10-Q filings.
Output: data/raw_facts.csv, one row per reported number, untouched.
"""
import json
import os
import sys
import time
import urllib.request

import pandas as pd

BRANDS = {  # ticker: SEC CIK number
    "VFC": 103379,    # VF Corp: The North Face, Vans, Timberland
    "COLM": 1050797,  # Columbia Sportswear: Columbia, Sorel, Mountain Hardwear
    "DECK": 910521,   # Deckers: HOKA, UGG, Teva
    "CROX": 1334036,  # Crocs: Crocs, HEYDUDE
    "YETI": 1670592,  # YETI: coolers, drinkware, bags
    "WWW": 110471,    # Wolverine World Wide: Merrell, Saucony
}

# The same idea gets different tag names across companies and years.
TAGS = {
    "inventory": ["InventoryNet"],
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"],
    "cogs": ["CostOfGoodsAndServicesSold", "CostOfRevenue", "CostOfGoodsSold"],
}

# SEC refuses requests without a User-Agent that names the tool and a real contact email.
# Set it once: export SEC_CONTACT_EMAIL=you@yourmail.com (kept out of the code on purpose).
CONTACT = os.environ.get("SEC_CONTACT_EMAIL") or sys.exit("Set SEC_CONTACT_EMAIL to your email first (SEC requires it).")
HEADERS = {"User-Agent": f"outdoor-brand-inventory-health {CONTACT}"}


def fetch(cik):
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60) as r:
        return json.load(r)


def main():
    rows = []
    for ticker, cik in BRANDS.items():
        facts = fetch(cik)["facts"]["us-gaap"]
        for measure, tags in TAGS.items():
            for priority, tag in enumerate(tags):
                for f in facts.get(tag, {}).get("units", {}).get("USD", []):
                    rows.append({"ticker": ticker, "measure": measure, "tag": tag, "tag_priority": priority,
                                 "start": f.get("start"), "end": f["end"], "value": f["val"],
                                 "form": f["form"], "filed": f["filed"], "accession": f["accn"]})
        time.sleep(0.2)  # SEC limit is 10 requests a second
    df = pd.DataFrame(rows)
    df.to_csv("data/raw_facts.csv", index=False)
    print(f"Saved {len(df):,} raw facts for {df.ticker.nunique()} brands")


if __name__ == "__main__":
    main()
