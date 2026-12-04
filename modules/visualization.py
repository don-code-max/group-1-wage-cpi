"""visualization module. See docs/data_contract.md for the shared table formats.

Owner: Luis Nikolai Cruzado. Each function returns a Matplotlib Figure.
"""
import numpy as np
from matplotlib.figure import Figure

from modules.forecast import forecast_at


def plot_forecast_vs_actual(log_cpi, region, origin=None, horizon=12):
    """Actual all-items CPI with the no-change baseline and ARIMA forecast.

    Forecasts are made at position `origin` using only data before it, then
    drawn over the months they predict. By default the last origin that still
    has `horizon` months of actual data after it is used.
    """
    if origin is None:
        origin = len(log_cpi) - horizon
    if origin < 24 or origin + horizon > len(log_cpi):
        raise ValueError("origin must leave 24+ months of history and `horizon` months of actuals")

    months = log_cpi.index
    future = months[origin:origin + horizon]

    fig = Figure(figsize=(8, 4.5))
    ax = fig.subplots()
    ax.plot(months, np.exp(log_cpi.values), color="black", linewidth=1.5, label="Actual CPI")
    for method, label, style in (("naive", "No-change baseline", "--"),
                                 ("arima", "ARIMA(0,1,1) with drift", "-")):
        fc = forecast_at(log_cpi, origin, method, horizon)
        ax.plot(future, np.exp(fc), style, linewidth=2, label=label)
    ax.axvline(months[origin], color="gray", linestyle=":", label="Forecast origin")

    ax.set_title(f"Region {region}: {horizon}-month CPI forecast vs actual")
    ax.set_xlabel("Month")
    ax.set_ylabel("All-items CPI (index, 2018 = 100 in own region)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    return fig
