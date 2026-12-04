"""Run the whole project pipeline: raw files -> cleaned tables -> analysis -> figures.

Usage:  python main.py            (about 1 minute; most of it is the Q3 forecast evaluation)
        python main.py --skip-forecast   (skip the slow rolling-origin forecast evaluation)

Outputs (all under outputs/):
    monthly.csv              integrated region-month table (CPI + wage in force)
    q1_order_erosion.csv     real-wage change per wage order, per region
    q1_summary.csv           average erosion per region with bootstrap interval
    q1_group_attribution.csv share of each commodity group in the CPI rise, per region
    q2_growth.csv            real-wage growth since Jan 2018, block-bootstrap intervals
    forecast_results.csv     Q3 rolling-origin errors (naive / drift / ARIMA)
    q3_projection.csv        real wage in 12 months if no new wage order is issued
    figures/*.png            figures used in the report
"""
import argparse
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from modules import forecast as fc
from modules import numpy_analysis as na
from modules import visualization as viz
from modules.acquisition import load_cpi, load_wage_lines
from modules.cleaning import clean_cpi, clean_wage
from modules.integration import build_monthly

log = logging.getLogger("main")

RAW = Path("data/raw")
OUT = Path("outputs")
FIG = OUT / "figures"
CPI_FILE = RAW / "psa_cpi_by_commodity_2018_2026.csv"
ALL_ITEMS = "00"
SEED = 42


# ----------------------------------------------------------------------------- inputs
def find_wage_pdf(raw_dir=RAW):
    """Return the NWPC wage-order PDF in raw_dir, with a clear error if it is missing."""
    pdfs = sorted(Path(raw_dir).glob("Summary*.pdf"))
    if not pdfs:
        raise FileNotFoundError(f"No wage-order PDF (Summary*.pdf) found in {raw_dir}")
    if len(pdfs) > 1:
        log.warning("Several wage PDFs found; using the last by name: %s", pdfs[-1].name)
    return pdfs[-1]


def check_inputs():
    if not CPI_FILE.exists():
        raise FileNotFoundError(f"CPI file not found: {CPI_FILE}")
    return find_wage_pdf()


# ----------------------------------------------------------------------------- reshaping
def to_matrices(monthly):
    """Pivot the monthly table into region x month arrays (rows sorted by region)."""
    wide = {col: monthly.pivot(index="region", columns="year_month", values=col)
            for col in ("real_wage_low", "wage_low", "order_id")}
    regions = list(wide["real_wage_low"].index)
    months = list(wide["real_wage_low"].columns)
    if wide["real_wage_low"].isna().any().any():
        raise ValueError("monthly table has gaps; every region needs every month")
    return (regions, months, wide["real_wage_low"].to_numpy(float),
            wide["wage_low"].to_numpy(float), wide["order_id"].to_numpy(str))


# ----------------------------------------------------------------------------- Q1
def run_q1(regions, real, nominal, orders):
    """Real-wage change per wage order (segments compounded), then a bootstrap per region."""
    per_order, summary = [], []
    for i, region in enumerate(regions):
        cyc_orders, erosion, complete = na.compute_cycle_erosion(real[i], nominal[i], orders[i])
        o, e, c = na.aggregate_cycles_by_order(cyc_orders, erosion, complete)
        per_order.append(pd.DataFrame({"region": region, "wage_order": o, "erosion": e, "complete": c}))
        full = e[c]
        if len(full) < 2:
            log.warning("Region %s has %d complete wage orders; bootstrap skipped", region, len(full))
            summary.append((region, len(full), np.nan, np.nan, np.nan))
            continue
        mean, lo, hi = na.bootstrap_erosion_ci(full, seed=SEED)
        summary.append((region, len(full), mean, lo, hi))
    summary = pd.DataFrame(summary, columns=["region", "n_orders", "avg_erosion", "ci_low", "ci_high"])
    return pd.concat(per_order, ignore_index=True), summary


def run_group_attribution(cpi_long, regions, start="2018-01", end="2026-08"):
    """Which commodity groups drove the CPI rise? National weights are an ESTIMATE (NNLS), not PSA's."""
    groups = cpi_long[cpi_long["commodity_code"] != ALL_ITEMS]
    pivot = groups.pivot_table(index=["region", "year_month"], columns="commodity_group", values="cpi_index")
    all_items = cpi_long[cpi_long["commodity_code"] == ALL_ITEMS].set_index(["region", "year_month"])["cpi_index"]
    ph = pivot.loc["PHILIPPINES"]
    weights = na.estimate_group_weights(ph.to_numpy(), all_items.loc["PHILIPPINES"].reindex(ph.index).to_numpy())
    log.info("Estimated national group weights sum to %.3f", weights.sum())
    rows = []
    for region in regions:
        g = pivot.loc[region]
        share = na.compute_group_attribution(weights, g.loc[start].to_numpy(), g.loc[end].to_numpy())
        rows.append(pd.Series(share, index=g.columns, name=region))
    return pd.DataFrame(rows).rename_axis("region").reset_index()


# ----------------------------------------------------------------------------- Q2
def run_q2(regions, real):
    growth_index = na.compute_growth_index(real)[:, -1]
    boot = na.block_bootstrap_growth(real, seed=SEED)
    spread, p_value = na.permutation_test_regional_spread(real, seed=SEED)
    log.info("Permutation test (supplementary): spread=%.4f p=%.3f", spread, p_value)
    q2 = pd.DataFrame({"region": regions, "growth_index": growth_index,
                       "annual_growth": boot["growth"], "ci_low": boot["ci_low"], "ci_high": boot["ci_high"],
                       "gap_low": boot["gap_low"], "gap_high": boot["gap_high"]})
    q2["differs_from_median"] = (q2["gap_low"] > 0) | (q2["gap_high"] < 0)
    return q2


# ----------------------------------------------------------------------------- Q3
def run_q3(raw_cpi, monthly, skip_forecast):
    log_cpi = fc.all_items_log_cpi(raw_cpi)
    if skip_forecast:
        results = pd.read_csv(OUT / "forecast_results.csv")
        log.info("Skipped forecast evaluation; using saved %s", OUT / "forecast_results.csv")
    else:
        fc.reset_fit_stats()
        results = fc.evaluate_all(log_cpi)
        results.to_csv(OUT / "forecast_results.csv", index=False)
        share = fc.FIT_STATS["not_converged"] / max(fc.FIT_STATS["fits"], 1)
        log.info("ARIMA fits that did not converge: %d of %d (%.1f%%)",
                 fc.FIT_STATS["not_converged"], fc.FIT_STATS["fits"], 100 * share)
    last = monthly[monthly["year_month"] == monthly["year_month"].max()].set_index("region")
    rows = []
    for region, wage in last["wage_low"].items():
        if region not in log_cpi:
            continue
        p = fc.project_real_wage(log_cpi[region], float(wage), horizon=12, method="arima")
        rows.append({"region": region, "nominal_wage": wage, **p})
    return results, pd.DataFrame(rows), log_cpi


# ----------------------------------------------------------------------------- main
def main(skip_forecast=False):
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    wage_pdf = check_inputs()
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)

    raw_cpi = load_cpi(CPI_FILE)
    cpi_long, _, _ = clean_cpi(raw_cpi)
    wages, _, _ = clean_wage(load_wage_lines(wage_pdf))
    monthly, _ = build_monthly(cpi_long, wages)  # modules.integration logs its own report
    monthly.to_csv(OUT / "monthly.csv", index=False)

    regions, months, real, nominal, orders = to_matrices(monthly)
    per_order, q1 = run_q1(regions, real, nominal, orders)
    per_order.to_csv(OUT / "q1_order_erosion.csv", index=False)
    q1.to_csv(OUT / "q1_summary.csv", index=False)
    run_group_attribution(cpi_long, regions).to_csv(OUT / "q1_group_attribution.csv", index=False)

    q2 = run_q2(regions, real)
    q2.to_csv(OUT / "q2_growth.csv", index=False)

    results, projection, log_cpi = run_q3(raw_cpi, monthly, skip_forecast)
    projection.to_csv(OUT / "q3_projection.csv", index=False)

    viz.plot_erosion_by_region(q1.dropna()).savefig(FIG / "q1_erosion_by_region.png", dpi=150)
    viz.plot_real_wage_growth(q2).savefig(FIG / "q2_real_wage_growth.png", dpi=150)
    viz.plot_forecast_vs_actual(log_cpi["NCR"], "NCR").savefig(FIG / "q3_forecast_vs_actual_NCR.png", dpi=150)
    viz.plot_real_wage_growth_intervals(q2).savefig(FIG / "q2_growth_intervals.png", dpi=150)
    viz.plot_projected_real_wage(projection).savefig(FIG / "q3_projection.png", dpi=150)
    log.info("Done. Tables in %s, figures in %s", OUT, FIG)
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--skip-forecast", action="store_true",
                        help="reuse outputs/forecast_results.csv instead of re-running the slow evaluation")
    sys.exit(main(parser.parse_args().skip_forecast))