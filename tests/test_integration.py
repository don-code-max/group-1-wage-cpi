import pandas as pd
import pytest

from modules.integration import build_monthly, expand_wage_to_months

MONTHS = ["2018-01", "2018-02", "2018-03", "2018-04"]


def wages(rows):
    return pd.DataFrame(rows, columns=["region", "wage_order", "effective_date", "total_low", "total_high"])


def cpi(regions, code="00"):
    rows = [(r, code, m, 100.0 + i) for r in regions for i, m in enumerate(MONTHS)]
    return pd.DataFrame(rows, columns=["region", "commodity_code", "year_month", "cpi_index"])


def test_order_before_window_sets_the_starting_wage():
    w = wages([("NCR", "WO 21", "2017-10-05", 475, 512)])
    out = expand_wage_to_months(w, MONTHS, ["NCR"])
    assert (out["wage_low"] == 475).all()


def test_mid_month_order_applies_to_its_whole_month():
    w = wages([("NCR", "WO 21", "2017-10-05", 475, 512), ("NCR", "WO 22", "2018-03-25", 500, 537)])
    out = expand_wage_to_months(w, MONTHS, ["NCR"]).set_index("year_month")
    assert out.loc["2018-02", "wage_low"] == 475
    assert out.loc["2018-03", "wage_low"] == 500
    assert out.loc["2018-04", "order_id"] == "WO 22"


def test_two_orders_in_same_month_use_the_later_one():
    w = wages([("NCR", "WO 1", "2018-02-01", 400, 420), ("NCR", "WO 2", "2018-02-20", 450, 470)])
    out = expand_wage_to_months(w, MONTHS, ["NCR"]).set_index("year_month")
    assert out.loc["2018-02", "wage_low"] == 450


def test_region_with_no_order_yet_is_nan_not_another_regions_wage():
    w = wages([("NCR", "WO 1", "2018-03-01", 500, 520), ("CAR", "WO 1", "2018-01-01", 300, 320)])
    out = expand_wage_to_months(w, MONTHS, ["NCR", "CAR"]).set_index(["region", "year_month"])
    assert pd.isna(out.loc[("NCR", "2018-01"), "wage_low"])
    assert out.loc[("CAR", "2018-01"), "wage_low"] == 300


def test_build_monthly_one_row_per_region_month_and_real_wage():
    w = wages([("NCR", "WO 1", "2017-12-01", 200, 220)])
    m, rep = build_monthly(cpi(["NCR"]), w, start="2018-01", end="2018-04")
    assert len(m) == 4 and not m.duplicated(["region", "year_month"]).any()
    assert m.loc[0, "real_wage_low"] == pytest.approx(200 / 1.00)
    assert m.loc[1, "real_wage_low"] == pytest.approx(200 / 1.01)
    assert rep["missing_wage_rows"] == 0


def test_unmatched_regions_are_reported_not_hidden():
    w = wages([("NCR", "WO 1", "2017-12-01", 200, 220)])
    m, rep = build_monthly(cpi(["NCR", "NIR"]), w, start="2018-01", end="2018-04")
    assert rep["regions_only_in_cpi"] == ["NIR"]
    assert set(m["region"]) == {"NCR"}


def test_only_all_items_rows_are_used():
    w = wages([("NCR", "WO 1", "2017-12-01", 200, 220)])
    both = pd.concat([cpi(["NCR"], "00"), cpi(["NCR"], "01")])
    m, _ = build_monthly(both, w, start="2018-01", end="2018-04")
    assert len(m) == 4


def test_missing_columns_raise():
    with pytest.raises(ValueError):
        build_monthly(cpi(["NCR"]).drop(columns=["cpi_index"]), wages([("NCR", "WO 1", "2017-12-01", 1, 1)]))
    with pytest.raises(ValueError):
        expand_wage_to_months(wages([]).drop(columns=["total_low"]), MONTHS, ["NCR"])


def test_no_common_region_raises():
    with pytest.raises(ValueError):
        build_monthly(cpi(["NIR"]), wages([("NCR", "WO 1", "2017-12-01", 1, 1)]))


def test_wage_orders_without_region_column_raises_valueerror():
    with pytest.raises(ValueError, match="region"):
        build_monthly(cpi(["NCR"]), wages([("NCR", "WO 1", "2017-12-01", 1, 1)]).drop(columns=["region"]))


def test_null_effective_date_raises_clear_error():
    w = wages([("NCR", "WO 1", None, 1, 1), ("NCR", "WO 2", "2017-12-01", 2, 2)])
    with pytest.raises(ValueError, match="no effective_date"):
        build_monthly(cpi(["NCR"]), w, start="2018-01", end="2018-04")

def test_missing_all_items_rows_gives_clear_error():
    only_food = cpi(["NCR"], "01")
    w = wages([("NCR", "WO 21", "2017-10-05", 475, 512)])
    with pytest.raises(ValueError, match="no all-items rows"):
        build_monthly(only_food, w, start="2018-01", end="2018-04")