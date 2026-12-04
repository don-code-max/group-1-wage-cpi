import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from modules.visualization import (plot_forecast_vs_actual, plot_erosion_by_region,
                                   plot_real_wage_growth)


def test_forecast_figure_runs_on_small_sample():
    rng = np.random.default_rng(0)
    idx = pd.date_range("2018-01-01", periods=70, freq="MS")
    log_cpi = pd.Series(np.log(100 * np.exp(np.cumsum(rng.normal(0.003, 0.004, 70)))), index=idx)
    fig = plot_forecast_vs_actual(log_cpi, "TEST")
    assert isinstance(fig, Figure)
    ax = fig.axes[0]
    assert ax.get_xlabel() and ax.get_ylabel()


def test_erosion_and_growth_figures_run_on_small_sample():
    q1 = pd.DataFrame({"region": ["NCR", "CAR", "I"],
                       "avg_erosion": [-0.05, -0.08, -0.03],
                       "ci_low": [-0.07, -0.11, -0.05],
                       "ci_high": [-0.03, -0.05, -0.01]})
    q2 = pd.DataFrame({"region": ["NCR", "CAR", "I"],
                       "growth_index": [110.0, 98.0, 104.0]})
    for fig in (plot_erosion_by_region(q1), plot_real_wage_growth(q2)):
        assert isinstance(fig, Figure)
        ax = fig.axes[0]
        assert ax.get_xlabel() and ax.get_ylabel() and ax.get_title()