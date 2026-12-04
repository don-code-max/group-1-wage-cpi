"""Integration: join the cleaned wage orders to monthly all-items CPI.

Owner: Don Derek Magpantay.
Inputs follow docs/data_contract.md:
    cpi_long    region, commodity_code, commodity_group, year_month (YYYY-MM), cpi_index
    wage_orders region, wage_order, effective_date, total_low, total_high, date_inferred
Output:
    monthly     region, year_month, cpi_all_items, wage_low, wage_high, real_wage_low, order_id
"""
import logging

import pandas as pd

logger = logging.getLogger(__name__)

ALL_ITEMS_CODE = "00"   # clean_cpi writes two-digit codes ("00" = ALL ITEMS)


def expand_wage_to_months(wage_orders, months, regions):
    """Give every region-month the wage order in force.

    Rule: an order applies from the calendar month it takes effect (so an order
    effective July 25 is used for all of July). If two orders start in the same
    month, the later one is used. Orders before the first month are kept so each
    region starts from its last order before the window.

    Parameters
    ----------
    wage_orders : DataFrame with region, wage_order, effective_date, total_low, total_high
    months : iterable of 'YYYY-MM' strings
    regions : iterable of region keys

    Returns
    -------
    DataFrame with region, year_month, wage_low, wage_high, order_id
    (wage columns are NaN where a region has no order yet).
    """
    required = {"region", "wage_order", "effective_date", "total_low", "total_high"}
    missing = required - set(wage_orders.columns)
    if missing:
        raise ValueError(f"wage_orders is missing columns: {sorted(missing)}")

    orders = wage_orders.copy()
    orders["effective_date"] = pd.to_datetime(orders["effective_date"])
    n_null = int(orders["effective_date"].isna().sum())
    if n_null:
        raise ValueError(f"wage_orders has {n_null} rows with no effective_date; clean them first")
    orders["month_start"] = orders["effective_date"].dt.to_period("M").dt.to_timestamp()
    orders = (orders.sort_values(["region", "effective_date"])
                    .drop_duplicates(["region", "month_start"], keep="last")
                    .sort_values("month_start"))

    grid = pd.MultiIndex.from_product([sorted(regions), sorted(months)],
                                      names=["region", "year_month"]).to_frame(index=False)
    grid["month_start"] = pd.PeriodIndex(grid["year_month"], freq="M").to_timestamp()
    grid = grid.sort_values("month_start")

    out = pd.merge_asof(grid, orders[["region", "month_start", "wage_order", "total_low", "total_high"]],
                        on="month_start", by="region", direction="backward")
    out = out.rename(columns={"total_low": "wage_low", "total_high": "wage_high", "wage_order": "order_id"})
    return out[["region", "year_month", "wage_low", "wage_high", "order_id"]].sort_values(
        ["region", "year_month"]).reset_index(drop=True)


def build_monthly(cpi_long, wage_orders, start="2018-01", end="2026-08"):
    """Merge all-items CPI with the wage in force, with integration checks.

    Returns
    -------
    (monthly, report) : DataFrame and a dict of check results
        report keys: cpi_rows, wage_rows, merged_rows, regions_only_in_cpi,
        regions_only_in_wage, duplicates, missing_wage_rows.

    Raises
    ------
    ValueError if required columns are missing, if the merge is not one row per
    region-month, or if no region matches between the two tables.
    """
    need_cpi = {"region", "commodity_code", "year_month", "cpi_index"}
    miss = need_cpi - set(cpi_long.columns)
    if miss:
        raise ValueError(f"cpi_long is missing columns: {sorted(miss)}")

    need_wage = {"region", "wage_order", "effective_date", "total_low", "total_high"}
    miss = need_wage - set(wage_orders.columns)
    if miss:
        raise ValueError(f"wage_orders is missing columns: {sorted(miss)}")

    cpi = cpi_long[cpi_long["commodity_code"].astype(str) == ALL_ITEMS_CODE]
    if cpi.empty:
        raise ValueError(
            f"cpi_long has no all-items rows (commodity_code == {ALL_ITEMS_CODE!r}); "
            "check that clean_cpi wrote two-digit codes")
    cpi = cpi[(cpi["year_month"] >= start) & (cpi["year_month"] <= end)]
    cpi = cpi[["region", "year_month", "cpi_index"]].rename(columns={"cpi_index": "cpi_all_items"})

    cpi_regions, wage_regions = set(cpi["region"]), set(wage_orders["region"])
    common = cpi_regions & wage_regions
    if not common:
        raise ValueError("No region appears in both CPI and wage tables; check the crosswalk")

    months = sorted(cpi["year_month"].unique())
    wage = expand_wage_to_months(wage_orders, months, common)
    cpi_common = cpi[cpi["region"].isin(common)]

    duplicates = int(cpi_common.duplicated(["region", "year_month"]).sum())
    merged = cpi_common.merge(wage, on=["region", "year_month"], how="left", validate="one_to_one")
    merged["real_wage_low"] = merged["wage_low"] / (merged["cpi_all_items"] / 100.0)
    merged = merged.sort_values(["region", "year_month"]).reset_index(drop=True)

    report = {
        "cpi_rows": len(cpi), "wage_rows": len(wage_orders), "merged_rows": len(merged),
        "regions_only_in_cpi": sorted(cpi_regions - wage_regions),
        "regions_only_in_wage": sorted(wage_regions - cpi_regions),
        "duplicates": duplicates,
        "missing_wage_rows": int(merged["wage_low"].isna().sum()),
    }
    logger.info("Integration report: %s", report)
    return merged[["region", "year_month", "cpi_all_items", "wage_low", "wage_high",
                   "real_wage_low", "order_id"]], report