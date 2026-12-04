import numpy as np
import pandas as pd
import pytest

from modules.forecast import forecast_at, forecast_arima, rolling_origin, project_real_wage, HORIZONS


@pytest.fixture
def series():
    rng = np.random.default_rng(0)
    cpi = 100 * np.exp(np.cumsum(rng.normal(0.003, 0.004, 90)))
    return pd.Series(np.log(cpi))


@pytest.mark.parametrize("method", ["naive", "drift", "arima"])
def test_no_leakage(series, method):
    t = 60
    clean = forecast_at(series, t, method, 12)
    tampered = series.copy()
    tampered.iloc[t:] = tampered.iloc[t:] * 10  # absurd future values
    assert np.allclose(clean, forecast_at(tampered, t, method, 12), equal_nan=True)


def test_horizon_output_length(series):
    out = rolling_origin(series)
    assert list(out.columns) == list(HORIZONS)
    assert set(out.index) == {"naive", "drift", "arima"}


def test_arima_failure_is_caught_and_logged(caplog):
    bad = pd.Series([np.nan] * 10)
    with caplog.at_level("WARNING"):
        out = forecast_arima(bad, 12)
    assert len(out) == 12 and np.isnan(out).all()
    assert "ARIMA failed" in caplog.text


def test_project_real_wage_hand_computed():
    idx = pd.date_range("2018-01-01", periods=60, freq="MS")
    log_cpi = pd.Series(np.log(np.linspace(100, 130, 60)), index=idx)
    out = project_real_wage(log_cpi, 500.0, method="naive")
    # no-change forecast: CPI stays at 130, so real wage = 500 / 1.30
    assert out["forecast_cpi"] == pytest.approx(130.0)
    assert out["projected_real_wage"] == pytest.approx(500.0 / 1.30)