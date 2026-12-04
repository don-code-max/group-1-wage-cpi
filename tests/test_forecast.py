import numpy as np
import pandas as pd
import pytest

from modules.forecast import forecast_at, forecast_arima, rolling_origin, HORIZONS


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