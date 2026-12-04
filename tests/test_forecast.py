import numpy as np
import pandas as pd
import pytest

from modules.forecast import (FIT_STATS, HORIZONS, METHODS, forecast_arima,
                              forecast_at, forecast_drift, project_real_wage,
                              reset_fit_stats, rolling_origin)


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
    with caplog.at_level("DEBUG"):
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


def test_drift_short_history_raises_valueerror():
    short = pd.Series(np.log(np.linspace(100, 110, 10)))
    with pytest.raises(ValueError, match="need more than window"):
        forecast_drift(short, 12)


def test_rolling_origin_rejects_missing_values(series):
    bad = series.copy()
    bad.iloc[50] = np.nan
    with pytest.raises(ValueError, match="missing values"):
        rolling_origin(bad)


def test_rolling_origin_rejects_short_series():
    with pytest.raises(ValueError, match="need at least"):
        rolling_origin(pd.Series(np.log(np.linspace(100, 110, 30))))


def test_convergence_stats_are_counted(series):
    reset_fit_stats()
    forecast_arima(series.iloc[:60], 12)
    assert FIT_STATS["fits"] == 1
    assert 0 <= FIT_STATS["not_converged"] <= FIT_STATS["fits"]


def test_projection_failure_is_logged_and_nan(series, caplog):
    bad = series.copy()
    bad.iloc[-3] = np.nan
    with caplog.at_level("WARNING"):
        out = project_real_wage(bad, 500.0)
    assert np.isnan(out["projected_real_wage"])
    assert "Projection failed" in caplog.text


def test_failed_origin_is_dropped_for_all_methods(series, monkeypatch):
    def flaky_arima(history, h):
        if len(history) % 2 == 0:  # fail at every other origin
            return np.full(h, np.nan)
        return np.repeat(history.iloc[-1], h)  # otherwise behave like no-change

    monkeypatch.setitem(METHODS, "arima", flaky_arima)
    out = rolling_origin(series)

    kept = [t for t in range(48, len(series) - 12 + 1) if t % 2 == 1]
    expected = [abs(np.exp(series.iloc[t - 1] - series.iloc[t + 11]) - 1) * 100
                for t in kept]
    # naive is averaged over the kept origins only, so both methods share origins
    assert out.loc["naive", 12] == pytest.approx(np.mean(expected))
    assert out.loc["arima", 12] == pytest.approx(out.loc["naive", 12])

def test_drift_short_history_raises_valueerror():
    short = pd.Series(np.log(np.linspace(100, 110, 10)))
    with pytest.raises(ValueError, match="need more than window"):
        forecast_drift(short, 12)


def test_rolling_origin_rejects_missing_values(series):
    bad = series.copy(); bad.iloc[50] = np.nan
    with pytest.raises(ValueError, match="missing values"):
        rolling_origin(bad)


def test_rolling_origin_rejects_short_series():
    with pytest.raises(ValueError, match="need at least"):
        rolling_origin(pd.Series(np.log(np.linspace(100, 110, 30))))


def test_convergence_stats_are_counted(series):
    reset_fit_stats()
    forecast_arima(series.iloc[:60], 12)
    assert FIT_STATS["fits"] == 1
    assert 0 <= FIT_STATS["not_converged"] <= FIT_STATS["fits"]


def test_projection_failure_is_logged_and_nan(series, caplog):
    bad = series.copy(); bad.iloc[-3] = np.nan
    with caplog.at_level("WARNING"):
        out = project_real_wage(bad, 500.0)
    assert np.isnan(out["projected_real_wage"])
    assert "Projection failed" in caplog.text