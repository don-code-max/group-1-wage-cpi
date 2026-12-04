import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from modules.visualization import (plot_forecast_vs_actual, plot_erosion_by_region,
                                   plot_real_wage_growth, plot_real_wage_growth_intervals,
                                   plot_projected_real_wage)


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

def test_erosion_figure_puts_most_negative_region_on_top():
    q1 = pd.DataFrame({"region": ["NCR", "CAR", "I"],
                       "avg_erosion": [-0.05, -0.08, -0.03],
                       "ci_low": [-0.07, -0.11, -0.05],
                       "ci_high": [-0.03, -0.05, -0.01]})
    ax = plot_erosion_by_region(q1).axes[0]
    widths = [patch.get_width() for patch in ax.patches]
    assert ax.yaxis_inverted()               # first bar is drawn at the top
    assert widths[0] == min(widths)          # and it is the largest loss

def test_growth_interval_figure_runs_and_is_labelled():
    q2 = pd.DataFrame({"region": ["NCR", "CAR", "I"],
                       "annual_growth": [0.012, 0.034, 0.036],
                       "ci_low": [-0.012, 0.002, 0.003],
                       "ci_high": [0.031, 0.070, 0.092]})
    ax = plot_real_wage_growth_intervals(q2).axes[0]
    assert len(ax.get_yticks()) == 3
    assert "%" in ax.get_xlabel() and ax.get_ylabel() and ax.get_title()


def test_projection_figure_runs_and_is_labelled():
    q3 = pd.DataFrame({"region": ["NCR", "CAR", "I"],
                       "current_real_wage": [545.0, 371.0, 360.0],
                       "projected_real_wage": [525.0, 356.0, 347.0]})
    ax = plot_projected_real_wage(q3).axes[0]
    assert len(ax.get_yticks()) == 3
    assert "pesos" in ax.get_xlabel() and "Scenario" in ax.get_title()