"""Run the Q3 forecast evaluation for all regions and save the results table."""
import logging

from modules.acquisition import load_cpi
from modules.forecast import (
    FIT_STATS,
    all_items_log_cpi,
    evaluate_all,
    reset_fit_stats,
)

logging.basicConfig(level=logging.WARNING)

CPI_PATH = "data/raw/psa_cpi_by_commodity_2018_2026.csv"
OUT_PATH = "outputs/forecast_results.csv"

df = load_cpi(CPI_PATH)
cpi_by_region = all_items_log_cpi(df)
print(f"Regions: {len(cpi_by_region)}")

reset_fit_stats()
results = evaluate_all(cpi_by_region)
results.to_csv(OUT_PATH, index=False)

print(FIT_STATS)
share = FIT_STATS["not_converged"] / FIT_STATS["fits"]
print(f"{share:.1%} of ARIMA fits did not converge")

# Average over regions, per method and horizon
print(results.groupby(["method", "horizon"])["mape"].mean().unstack().round(2))