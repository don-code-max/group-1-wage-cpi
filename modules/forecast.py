"""forecast module. See docs/data_contract.md for the shared table formats.

Owner: Luis Nikolai Cruzado. Q3: compare no-change, drift and ARIMA(0,1,1)
forecasts of log CPI with rolling-origin evaluation.
"""
import logging
import warnings

import numpy as np
import pandas as pd
from statsmodels.tools.sm_exceptions import ConvergenceWarning
from statsmodels.tsa.arima.model import ARIMA

log = logging.getLogger(__name__)

HORIZONS = (1, 3, 6, 12)
MIN_TRAIN = 48

FIT_STATS = {"fits": 0, "not_converged": 0}


def reset_fit_stats():
    """Zero the ARIMA fit counters (call before an evaluation run)."""
    FIT_STATS["fits"] = 0
    FIT_STATS["not_converged"] = 0


def forecast_naive(history, h):
    """No-change: repeat the last observed log CPI."""
    return np.repeat(history.iloc[-1], h)


def forecast_drift(history, h, window=12):
    """Extend the average monthly change of the last `window` months."""
    if len(history) <= window:
        raise ValueError(
            f"history has {len(history)} observations; need more than window={window}")
    slope = (history.iloc[-1] - history.iloc[-1 - window]) / window
    return history.iloc[-1] + slope * np.arange(1, h + 1)

def forecast_arima(history, h, min_obs=24):
    """ARIMA(0,1,1) with drift. Returns NaNs (and logs at DEBUG) if the fit fails.

    statsmodels does not always raise on bad input (it can return zeros), so
    the input and the output are both checked explicitly. Fits that did not
    converge are counted in FIT_STATS.
    """
    values = np.asarray(history, dtype=float)
    if len(values) < min_obs or not np.isfinite(values).all():
        log.debug("ARIMA failed: need at least %d finite observations", min_obs)
        return np.full(h, np.nan)
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            fit = ARIMA(values, order=(0, 1, 1), trend="t").fit()
            out = np.asarray(fit.forecast(h))
    except Exception as exc:
        log.debug("ARIMA failed: %s", exc)
        return np.full(h, np.nan)
    FIT_STATS["fits"] += 1
    if any(issubclass(w.category, ConvergenceWarning) for w in caught):
        FIT_STATS["not_converged"] += 1
    if not np.isfinite(out).all():
        log.debug("ARIMA failed: forecast was not finite")
        return np.full(h, np.nan)
    return out


METHODS = {"naive": forecast_naive, "drift": forecast_drift, "arima": forecast_arima}


def forecast_at(log_cpi, t, method, h):
    """Forecast h steps ahead using ONLY observations before position t."""
    history = log_cpi.iloc[:t]
    return METHODS[method](history, h)


def rolling_origin(log_cpi, min_train=MIN_TRAIN, horizons=HORIZONS):
    """Mean absolute percent error (on the CPI level) per method and horizon.

    `log_cpi` must be a pandas Series of log CPI with no missing values and at
    least `min_train + max(horizons)` observations.
    """
    if not isinstance(log_cpi, pd.Series):
        raise TypeError("log_cpi must be a pandas Series")
    if log_cpi.isna().any():
        raise ValueError("log_cpi contains missing values; clean the series first")
    hmax = max(horizons)
    if len(log_cpi) < min_train + hmax:
        raise ValueError(f"need at least {min_train + hmax} observations, got {len(log_cpi)}")
    rows, dropped = [], 0
    for t in range(min_train, len(log_cpi) - hmax + 1):
        origin_rows = []
        for name in METHODS:
            fc = forecast_at(log_cpi, t, name, hmax)
            for h in horizons:
                actual = log_cpi.iloc[t + h - 1]
                err = abs(np.exp(fc[h - 1] - actual) - 1) * 100
                origin_rows.append((name, h, err))
        if any(np.isnan(e) for _, _, e in origin_rows):
            dropped += 1  # a method failed here: drop this origin for ALL methods
            continue
        rows.extend(origin_rows)
    if dropped:
        log.warning("%d origin(s) dropped because a method failed", dropped)
    if not rows:
        raise ValueError("every origin failed; nothing to evaluate")
    df = pd.DataFrame(rows, columns=["method", "horizon", "mape"])
    return df.groupby(["method", "horizon"])["mape"].mean().unstack()

REGION_KEYS = {
    "National Capital Region (NCR)": "NCR",
    "Cordillera Administrative Region (CAR)": "CAR",
    "Region I (Ilocos Region)": "I",
    "Region II (Cagayan Valley)": "II",
    "Region III (Central Luzon)": "III",
    "Region IV-A (CALABARZON)": "IV-A",
    "MIMAROPA Region": "IV-B",
    "Region V (Bicol Region)": "V",
    "Region VI (Western Visayas)": "VI",
    "Region VII (Central Visayas)": "VII",
    "Region VIII (Eastern Visayas)": "VIII",
    "Region IX (Zamboanga Peninsula)": "IX",
    "Region X (Northern Mindanao)": "X",
    "Region XI (Davao Region)": "XI",
    "Region XII (SOCCSKSARGEN)": "XII",
    "Bangsamoro Autonomous Region in Muslim Mindanao (BARMM)": "BARMM",
    "Region XIII (Caraga)": "XIII",
    "Negros Island Region (NIR)": "NIR",
}


def all_items_log_cpi(df):
    """Turn load_cpi() output into {region_key: log all-items CPI Series}.

    Each Series is indexed by month. Annual 'Ave' columns and trailing empty
    months are dropped. A region with a gap in the middle is skipped and logged.
    """
    label_cols = ("Geolocation", "Commodity Description")
    month_cols = [c for c in df.columns
                  if c not in label_cols and not c.endswith("Ave")]
    months = pd.to_datetime(month_cols, format="%Y %b")
    items = df["Commodity Description"].str.strip()
    all_items = df[items == "0 - ALL ITEMS"]

    out = {}
    for _, row in all_items.iterrows():
        name = str(row["Geolocation"]).strip().lstrip(".").strip()
        key = REGION_KEYS.get(name)
        if key is None:
            if name != "PHILIPPINES":
                log.warning("Unmapped region skipped: %s", name)
            continue
        s = pd.Series(row[month_cols].astype(float).values, index=months).dropna()
        expected = len(pd.date_range(s.index[0], s.index[-1], freq="MS"))
        if len(s) != expected:
            log.warning("Region %s has gaps in its CPI series; skipped", key)
            continue
        out[key] = np.log(s)
    return out


def evaluate_all(cpi_by_region, min_train=MIN_TRAIN, horizons=HORIZONS):
    """Run rolling_origin for every region. Returns (region, method, horizon, mape)."""
    frames = []
    for region, s in cpi_by_region.items():
        if len(s) < min_train + max(horizons):
            log.warning("Region %s too short (%d months); skipped", region, len(s))
            continue
        res = rolling_origin(s, min_train, horizons)
        res = res.stack().rename("mape").reset_index()
        res.insert(0, "region", region)
        frames.append(res)
    return pd.concat(frames, ignore_index=True)

def project_real_wage(log_cpi, nominal_wage, horizon=12, method="arima"):
    """Real wage `horizon` months ahead if NO new wage order is issued.

    projected real wage = nominal wage / (forecast CPI / 100), in 2018 pesos
    (each region's CPI is 100 in its own 2018). The nominal wage is held
    constant: no wage-order sizes are invented. Uses all data in `log_cpi`.
    If the forecast fails, the projection is NaN and the failure is logged.
    """
    fc = forecast_at(log_cpi, len(log_cpi), method, horizon)
    if np.isnan(fc).any():
        log.warning("Projection failed: %s forecast was not available", method)
    cpi_now = float(np.exp(log_cpi.iloc[-1]))
    cpi_future = float(np.exp(fc[-1]))
    return {
        "cpi_now": cpi_now,
        "forecast_cpi": cpi_future,
        "current_real_wage": nominal_wage / (cpi_now / 100),
        "projected_real_wage": nominal_wage / (cpi_future / 100),
    }