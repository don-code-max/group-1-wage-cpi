import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from modules.visualization import plot_forecast_vs_actual


def test_forecast_figure_runs_on_small_sample():
    rng = np.random.default_rng(0)
    idx = pd.date_range("2018-01-01", periods=70, freq="MS")
    log_cpi = pd.Series(np.log(100 * np.exp(np.cumsum(rng.normal(0.003, 0.004, 70)))), index=idx)
    fig = plot_forecast_vs_actual(log_cpi, "TEST")
    assert isinstance(fig, Figure)
    ax = fig.axes[0]
    assert ax.get_xlabel() and ax.get_ylabel()