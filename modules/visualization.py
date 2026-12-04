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

def plot_erosion_by_region(q1):
    """Average real-wage erosion per wage-order cycle, by region, with 95% interval.

    `q1` needs columns: region, avg_erosion (fraction), ci_low, ci_high.
    Bars are sorted so the largest loss is at the top.
    """
    q1 = q1.sort_values("avg_erosion", ascending=True).reset_index(drop=True)
    pct = q1["avg_erosion"] * 100
    err_low = pct - q1["ci_low"] * 100
    err_high = q1["ci_high"] * 100 - pct

    fig = Figure(figsize=(8, 6))
    ax = fig.subplots()
    ax.barh(q1["region"], pct, xerr=[err_low, err_high], color="#4C78A8", capsize=3)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.invert_yaxis()
    ax.set_title("Average real-wage change per wage-order cycle, by region")
    ax.set_xlabel("Change in real wage over a cycle (%), bars show 95% bootstrap interval")
    ax.set_ylabel("Region")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    return fig


def plot_real_wage_growth(q2):
    """Ranked bar chart of cumulative real-wage growth since Jan 2018.

    `q2` needs columns: region, growth_index (Jan 2018 = 100).
    Each region's CPI is 100 in its own 2018, so compare growth, not levels.
    """
    q2 = q2.sort_values("growth_index", ascending=False).reset_index(drop=True)

    fig = Figure(figsize=(8, 5))
    ax = fig.subplots()
    ax.bar(q2["region"], q2["growth_index"], color="#59A14F")
    ax.axhline(100, color="black", linewidth=0.8, linestyle="--", label="Jan 2018 = 100")
    ax.set_title("Real minimum wage index by region, end of window")
    ax.set_xlabel("Region")
    ax.set_ylabel("Real wage index (Jan 2018 = 100)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    return fig

def plot_real_wage_growth_intervals(q2):
    """Dot-and-interval chart of annualised real-wage growth by region.

    `q2` needs columns: region, annual_growth, ci_low, ci_high. Growth and
    interval are fractions per year and are drawn in %. The interval is each
    region's own 95% interval. Highest growth is at the top; the dashed line
    marks the median region.
    """
    q2 = q2.sort_values("annual_growth", ascending=False).reset_index(drop=True)
    pct = q2["annual_growth"] * 100
    err_low = (pct - q2["ci_low"] * 100).to_numpy()
    err_high = (q2["ci_high"] * 100 - pct).to_numpy()
    ypos = np.arange(len(q2))

    fig = Figure(figsize=(8, 6))
    ax = fig.subplots()
    ax.errorbar(pct.to_numpy(), ypos, xerr=[err_low, err_high], fmt="o",
                color="#59A14F", capsize=3)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.axvline(pct.median(), color="gray", linestyle="--", label="Median region")
    ax.set_yticks(ypos)
    ax.set_yticklabels(q2["region"])
    ax.invert_yaxis()
    ax.set_title("Annualised real minimum wage growth by region, Jan 2018 to Aug 2026")
    ax.set_xlabel("Real wage growth (% per year), bars show 95% interval")
    ax.set_ylabel("Region")
    ax.legend()
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    return fig


def plot_projected_real_wage(q3):
    """Current vs projected real minimum wage by region (a scenario, not a forecast of policy).

    `q3` needs columns: region, current_real_wage, projected_real_wage, in 2018
    pesos per day. Projected = current nominal wage / forecast CPI in 12 months,
    with NO new wage order. Regions are sorted so the highest wage is at the top.
    """
    if "region" not in q3.columns:
        q3 = q3.reset_index()
    q3 = q3.sort_values("current_real_wage").reset_index(drop=True)
    ypos = np.arange(len(q3))

    fig = Figure(figsize=(8, 6))
    ax = fig.subplots()
    ax.hlines(ypos, q3["projected_real_wage"], q3["current_real_wage"],
              color="gray", linewidth=1.5)
    ax.scatter(q3["current_real_wage"], ypos, color="#4C78A8", zorder=3, label="Current")
    ax.scatter(q3["projected_real_wage"], ypos, color="#E15759", zorder=3,
               label="Projected in 12 months, no new wage order")
    ax.set_yticks(ypos)
    ax.set_yticklabels(q3["region"])
    ax.set_title("Scenario: real minimum wage if no new wage order is issued")
    ax.set_xlabel("Real minimum wage (2018 pesos per day)")
    ax.set_ylabel("Region")
    ax.legend(loc="lower right")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    return fig

