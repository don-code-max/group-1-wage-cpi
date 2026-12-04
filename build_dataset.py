"""Build the integrated monthly table (CPI all-items + wage in force) from the raw files."""
import logging
from pathlib import Path

from modules.acquisition import load_cpi, load_wage_lines
from modules.cleaning import clean_cpi, clean_wage
from modules.integration import build_monthly

logging.basicConfig(level=logging.WARNING)

RAW = Path("data/raw")
OUT = Path("outputs")

cpi, _, _ = clean_cpi(load_cpi(RAW / "psa_cpi_by_commodity_2018_2026.csv"))
wages, _, _ = clean_wage(load_wage_lines(next(RAW.glob("Summary*.pdf"))))
monthly, report = build_monthly(cpi, wages)

print(report)
OUT.mkdir(exist_ok=True)
monthly.to_csv(OUT / "monthly.csv", index=False)
print(f"Saved {len(monthly)} rows to {OUT / 'monthly.csv'}")