"""forecast module. See docs/data_contract.md for the shared table formats.

Owner: Luis Nikolai Cruzado. Q3: compare no-change, drift and ARIMA(0,1,1)
forecasts of log CPI with rolling-origin evaluation.
"""
import logging

import numpy as np
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA

log = logging.getLogger(__name__)

HORIZONS = (1, 3, 6, 12)
MIN_TRAIN = 48


def forecast_naive(history, h):
    """No-change: repeat the last observed log CPI."""
    return np.repeat(history.iloc[-1], h)


def forecast_drift(history, h, window=12):
    """Extend the average monthly change of the last `window` months."""
    slope = (history.iloc[-1] - history.iloc[-1 - window]) / window
    return history.iloc[-1] + slope * np.arange(1, h + 1)


def forecast_arima(history, h, min_obs=24):
    """ARIMA(0,1,1) with drift. Returns NaNs (and logs) if the fit fails.

    statsmodels does not always raise on bad input (it can return zeros),
    so the input and the output are both checked explicitly.
    """
    values = np.asarray(history, dtype=float)
    if len(values) < min_obs or not np.isfinite(values).all():
        log.warning("ARIMA failed: need at least %d finite observations", min_obs)
        return np.full(h, np.nan)
    try:
        fit = ARIMA(values, order=(0, 1, 1), trend="t").fit()
        out = np.asarray(fit.forecast(h))
    except Exception as exc:
        log.warning("ARIMA failed: %s", exc)
        return np.full(h, np.nan)
    if not np.isfinite(out).all():
        log.warning("ARIMA failed: forecast was not finite")
        return np.full(h, np.nan)
    return out


METHODS = {"naive": forecast_naive, "drift": forecast_drift, "arima": forecast_arima}


def forecast_at(log_cpi, t, method, h):
    """Forecast h steps ahead using ONLY observations before position t."""
    history = log_cpi.iloc[:t]
    return METHODS[method](history, h)


def rolling_origin(log_cpi, min_train=MIN_TRAIN, horizons=HORIZONS):
    """Mean absolute percent error (on the CPI level) per method and horizon."""
    hmax = max(horizons)
    rows = []
    for t in range(min_train, len(log_cpi) - hmax + 1):
        for name in METHODS:
            fc = forecast_at(log_cpi, t, name, hmax)
            for h in horizons:
                actual = log_cpi.iloc[t + h - 1]
                err = abs(np.exp(fc[h - 1] - actual) - 1) * 100
                rows.append((name, h, err))
    df = pd.DataFrame(rows, columns=["method", "horizon", "mape"])
    return df.groupby(["method", "horizon"])["mape"].mean().unstack()