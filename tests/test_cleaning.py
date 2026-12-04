"""Tests for modules/cleaning.py (Carlos)."""
from pathlib import Path
import pandas as pd
import pytest
from modules.acquisition import load_cpi, load_wage_lines
from modules.cleaning import clean_cpi, clean_wage

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
CPI_FILE = RAW / "psa_cpi_by_commodity_2018_2026.csv"
PDF_FILE = next(RAW.glob("Summary-of-DMWR*.pdf"))


@pytest.fixture(scope="module")
def cpi_result():
    return clean_cpi(load_cpi(CPI_FILE))


@pytest.fixture(scope="module")
def wage_result():
    return clean_wage(load_wage_lines(PDF_FILE))


# ---------- CPI
def test_cpi_shape_and_no_missing(cpi_result):
    out, before, after = cpi_result
    assert list(out.columns) == ["region", "commodity_code", "commodity_group", "year_month", "cpi_index"]
    assert out["year_month"].min() == "2018-01" and out["year_month"].max() == "2026-08"
    assert len(out) == 19 * 14 * 104
    assert after["missing"] == 0 and after["duplicates"] == 0
    assert before["missing"] > 0         


def test_cpi_regions_use_contract_keys(cpi_result):
    out, _, _ = cpi_result
    assert "IV-B" in set(out["region"]) and "BARMM" in set(out["region"])
    assert not any(r.startswith("..") for r in out["region"])


def test_cpi_unknown_region_raises():
    df = pd.DataFrame({"Geolocation": ["..Atlantis"], "Commodity Description": ["0 - ALL ITEMS"],
                       "2018 Jan": [100.0]})
    with pytest.raises(ValueError):
        clean_cpi(df)


# ---------- wage: small synthetic inputs
def test_footnote_marks_removed():
    lines = [(1, "ARMM** RA 6727 July 1, 1989 79.00-89.00 79.00-89.00"),
             (1, "WO 17 23-Apr-18 June 15, 2018 280.00 280.00")]
    out, _, _ = clean_wage(lines)
    assert set(out["region"]) == {"BARMM"}
    assert not out["region"].str.contains(r"\*").any()
    assert not out["wage_order"].str.contains(r"\*").any()


def test_alias_rows_go_to_right_region():
    lines = [(1, "CMR RA 6727 July 1, 1989 79.00-89.00 79.00-89.00"),
             (1, "XII WO 01 21-Oct-90 Nov. 11, 1990 85.00-103.00 85.00-103.00"),
             (1, "CARAGA RA 6727 July 1, 1989 79.00-89.00 79.00-89.00"),
             (1, "XIII*** WO 01 17-Aug-98 Sept. 5, 1998 142.00-146.00 142.00-146.00")]
    out, _, _ = clean_wage(lines)
    assert set(out["region"]) == {"XII", "XIII"}
    assert out.loc[out.region == "XII", "total_low"].iloc[0] == 85.0
    assert out.loc[out.region == "XIII", "total_low"].iloc[0] == 142.0


def test_effectivity_is_last_date_on_line():
    out, _, _ = clean_wage([(1, "NCR WO 22 30-Oct-18 Nov. 22, 2018 500.00-537.00 500.00-537.00")])
    assert out["effective_date"].iloc[0] == pd.Timestamp("2018-11-22")


def test_integer_range_is_parsed():
    out, _, _ = clean_wage([(1, "IV-A**** WO IVA-17 30-May-16 July 1, 2016 285-366 12.50 285-378.50")])
    assert out["total_low"].iloc[0] == 285.0 and out["total_high"].iloc[0] == 378.5


@pytest.mark.parametrize("text,expected", [
    ("Jan . 1, 2025", "2025-01-01"), ("Oct, 1, 1999", "1999-10-01"),
    ("Jan. 1/2014", "2014-01-01"), ("30-Apr-19", "2019-04-30"), ("Feb.6, 1997", "1997-02-06")])
def test_odd_date_formats(text, expected):
    from modules.cleaning import parse_dates
    assert parse_dates(text)[-1][0] == pd.Timestamp(expected)


def test_relative_dates_flagged_inferred():
    lines = [(1, "IX RA 6727 July 1, 1989 79.00-89.00 79.00-89.00"),
             (1, "WO 15 09-Jun-08 July 3, 2008 220.00 20.00 240.00"),
             (1, "3 months after effectivity 225.00 15.00 240.00")]
    out, _, _ = clean_wage(lines)
    assert bool(out["date_inferred"].iloc[-1]) is True
    assert out["effective_date"].iloc[-1] == pd.Timestamp("2008-10-03")


def test_wrapped_relative_date_flagged_inferred():
    lines = [(1, "IV-A**** WO IVA-19 30-May-22 June 30 2022 334.00-435.00 334.00-435.00"),
             (1, "6 months after"), (1, "effectivity of 1st"), (1, "tranche (Dec. 30,"),
             (1, "2022) 350.00-470.00 350.00-470.00")]
    out, _, _ = clean_wage(lines)
    assert out["date_inferred"].tolist() == [False, True]
    assert out["effective_date"].iloc[-1] == pd.Timestamp("2022-12-30")


# wage: real PDF
def test_all_17_contract_regions_present(wage_result):
    out, _, _ = wage_result
    assert set(out["region"]) == {"NCR", "CAR", "I", "II", "III", "IV-A", "IV-B", "V", "VI", "VII",
                                  "VIII", "IX", "X", "XI", "XII", "XIII", "BARMM"}


def test_dates_in_order_within_region_since_2017(wage_result):
    out, _, _ = wage_result
    recent = out[out["effective_date"] >= "2017-01-01"]
    for region, g in recent.groupby("region"):
        assert g["effective_date"].is_monotonic_increasing, region


def test_total_low_never_decreases_since_2017(wage_result):
    out, _, _ = wage_result
    recent = out[out["effective_date"] >= "2017-01-01"]
    for region, g in recent.groupby("region"):
        assert (g["total_low"].diff().dropna() >= 0).all(), region


def test_every_region_has_a_pre_2018_start_row(wage_result):
    out, _, _ = wage_result
    for region, g in out.groupby("region"):
        assert (g["effective_date"] < "2018-01-01").any(), region


def test_under_wo_note_does_not_relabel_the_order():
    out, _, _ = clean_wage([
        (1, "IV-B**** WO IV-B-09 09-Oct-18 Nov. 27, 2018 283.00-320.00 283.00-320.00"),
        (1, "under WO IV-B-08 (P283+11) Feb. 1, 2019 294.00-320.00 294.00-320.00")])
    assert out["wage_order"].tolist() == ["WO IV-B-09", "WO IV-B-09"]


def test_no_order_id_reappears_after_another_order(wage_result):
    out, _, _ = wage_result
    for region, g in out.groupby("region"):
        ids = g.sort_values("effective_date")["wage_order"].tolist()
        blocks = [x for i, x in enumerate(ids) if i == 0 or x != ids[i - 1]]
        assert len(blocks) == len(set(blocks)), (region, blocks)


def test_iv_b_feb_2019_row_is_wo_iv_b_09(wage_result):
    out, _, _ = wage_result
    row = out[(out.region == "IV-B") & (out.effective_date == "2019-02-01")]
    assert row["wage_order"].tolist() == ["WO IV-B-09"]


def test_barmm_latest_row_is_wo_04_at_386(wage_result):
    out, _, _ = wage_result
    last = out[out.region == "BARMM"].sort_values("effective_date").iloc[-1]
    assert (last["wage_order"], last["total_low"], last["effective_date"]) == (
        "WO 04", 386.0, pd.Timestamp("2025-07-17"))
