"""NumPy analysis functions for Q1 real-wage erosion and Q2 regional growth."""

import numpy as np
from scipy.optimize import nnls


def compute_real_wage(wage, cpi):
    """Compute real wage in 2018 pesos using wage / (cpi / 100).

    Parameters
    ----------
    wage : np.ndarray
        Nominal wage array of shape (regions, months).
    cpi : np.ndarray
        CPI array of shape (regions, months) with base 2018 = 100.

    Returns
    -------
    np.ndarray
        Real wage array of shape (regions, months) in 2018 pesos.

    Raises
    ------
    ZeroDivisionError
        If cpi contains zeros (produces inf/nan for NumPy float arrays).
    """
    return wage / (cpi / 100.0)


def compute_cycle_erosion(real_wage, nominal_wage, order_ids):
    """Real-wage erosion per cycle for one region's 1-D timeline.

    A new cycle starts whenever the order id OR the nominal wage changes, so
    wage tranches inside one order are not mistaken for erosion.

    Parameters
    ----------
    real_wage : array-like
        1-D array of monthly real wages (length >= 2).
    nominal_wage : array-like
        1-D array of monthly nominal wages (same length as real_wage).
    order_ids : array-like
        1-D array of wage-order identifiers per month (same length as real_wage).

    Returns
    -------
    tuple[np.ndarray, np.ndarray, np.ndarray]
        (cycle_orders, erosion, complete), where complete is False for the first
        cycle (starts mid-cycle) and the last cycle (still open), and True otherwise.

    Raises
    ------
    ValueError
        If input arrays differ in length, have fewer than 2 months, or contain NaN.
    """
    real_wage, nominal_wage, order_ids = map(np.asarray, (real_wage, nominal_wage, order_ids))
    n = len(real_wage)
    if n < 2 or len(nominal_wage) != n or len(order_ids) != n:
        raise ValueError("real_wage, nominal_wage and order_ids must have the same length (>= 2)")
    if np.isnan(real_wage).any() or np.isnan(nominal_wage.astype(float)).any():
        raise ValueError("NaN in wage series; fill or drop it before computing cycles")

    change_idx = np.union1d(
        np.flatnonzero(np.diff(nominal_wage) != 0) + 1,
        np.flatnonzero(order_ids[1:] != order_ids[:-1]) + 1,
    )
    starts = np.concatenate(([0], change_idx)).astype(int)
    ends = np.concatenate((change_idx - 1, [n - 1])).astype(int)

    complete = np.ones(len(starts), dtype=bool)
    complete[0] = complete[-1] = False
    return order_ids[starts], (real_wage[ends] / real_wage[starts]) - 1.0, complete


def aggregate_cycles_by_order(cycle_orders, erosion, complete):
    """Compound segment-level erosions into one erosion value per wage order.

    Compounds segments within each contiguous wage order as:
    (1 + e1) * (1 + e2) * ... - 1. An order is complete only if all of its
    segments are complete. Use only complete orders in bootstrap_erosion_ci.

    Parameters
    ----------
    cycle_orders : array-like
        1-D array of wage-order identifiers returned by compute_cycle_erosion.
    erosion : array-like
        1-D array of segment erosion values returned by compute_cycle_erosion.
    complete : array-like
        1-D boolean array of segment completeness flags.

    Returns
    -------
    tuple[np.ndarray, np.ndarray, np.ndarray]
        (orders, order_erosion, order_complete) with one entry per wage order.

    Raises
    ------
    ValueError
        If inputs are empty, have mismatched lengths, contain NaN, or have any
        erosion <= -1.0.
    """
    cycle_orders = np.asarray(cycle_orders)
    erosion = np.asarray(erosion, dtype=float)
    complete = np.asarray(complete, dtype=bool)

    n = len(cycle_orders)
    if n == 0 or len(erosion) != n or len(complete) != n:
        raise ValueError("cycle_orders, erosion, and complete must be non-empty and the same length")
    if np.isnan(erosion).any() or np.any(erosion <= -1.0):
        raise ValueError("erosion must not contain NaN or values <= -1.0")

    change_idx = np.flatnonzero(cycle_orders[1:] != cycle_orders[:-1]) + 1
    starts = np.concatenate(([0], change_idx)).astype(int)

    orders = cycle_orders[starts]
    order_erosion = np.expm1(np.add.reduceat(np.log1p(erosion), starts))
    order_complete = np.logical_and.reduceat(complete, starts)
    return orders, order_erosion, order_complete


def bootstrap_erosion_ci(erosions, n_boot=1000, ci=0.95, seed=42):
    """Compute mean erosion and a vectorised bootstrap confidence interval.

    Parameters
    ----------
    erosions : array-like
        1-D array of cycle erosion values (at least 2 values, no NaN).
    n_boot : int, optional
        Number of bootstrap resamples (default 1000).
    ci : float, optional
        Confidence level between 0 and 1 (default 0.95).
    seed : int, optional
        Fixed random seed for reproducibility (default 42).

    Returns
    -------
    tuple[float, float, float]
        (mean_erosion, ci_low, ci_high).

    Raises
    ------
    ValueError
        If erosions has fewer than 2 values or contains NaN.
    """
    erosions = np.asarray(erosions, dtype=float)
    if erosions.size < 2:
        raise ValueError("bootstrap needs at least 2 cycle erosions")
    if np.isnan(erosions).any():
        raise ValueError("erosions contain NaN")

    rng = np.random.default_rng(seed)
    samples = rng.choice(erosions, size=(n_boot, len(erosions)), replace=True)
    boot_means = samples.mean(axis=1)
    alpha = (1.0 - ci) / 2.0
    ci_low, ci_high = np.percentile(boot_means, [alpha * 100.0, (1.0 - alpha) * 100.0])
    return float(erosions.mean()), float(ci_low), float(ci_high)


def estimate_group_weights(group_cpi, all_items_cpi):
    """Estimate non-negative commodity group weights using NNLS.

    Parameters
    ----------
    group_cpi : array-like
        2-D array of commodity group CPI indices with shape (months, groups).
    all_items_cpi : array-like
        1-D array of all-items CPI index with shape (months,).

    Returns
    -------
    np.ndarray
        1-D array of estimated non-negative weights of shape (groups,).

    Raises
    ------
    ValueError
        If input shapes do not match (months, groups) and (months,), or if
        either input contains NaN.
    """
    group_cpi = np.asarray(group_cpi, dtype=float)
    all_items_cpi = np.asarray(all_items_cpi, dtype=float)
    if group_cpi.ndim != 2 or all_items_cpi.shape != (group_cpi.shape[0],):
        raise ValueError("group_cpi must be (months, groups) and all_items_cpi (months,)")
    if np.isnan(group_cpi).any() or np.isnan(all_items_cpi).any():
        raise ValueError("CPI inputs contain NaN; cut the series to months with data first")

    weights, _ = nnls(group_cpi, all_items_cpi)
    return weights


def compute_group_attribution(weights, group_cpi_start, group_cpi_end):
    """Compute each commodity group's share of total CPI change over a period.

    Parameters
    ----------
    weights : np.ndarray
        1-D array of commodity group weights.
    group_cpi_start : np.ndarray
        1-D array of commodity group CPI values at the start of the period.
    group_cpi_end : np.ndarray
        1-D array of commodity group CPI values at the end of the period.

    Returns
    -------
    np.ndarray
        1-D array of attribution shares summing to 1 (or all zeros if total change is 0).

    Raises
    ------
    ValueError
        If input arrays have incompatible shapes for element-wise operations.
    """
    contributions = weights * (group_cpi_end - group_cpi_start)
    total = contributions.sum()
    if np.isclose(total, 0.0):
        return np.zeros_like(contributions)
    return contributions / total


def compute_growth_index(real_wage):
    """Compute the real-wage growth index indexed to 100 at month 0.

    Parameters
    ----------
    real_wage : np.ndarray
        2-D array of real wages with shape (regions, months).

    Returns
    -------
    np.ndarray
        2-D array of growth indices with shape (regions, months), where column 0 is 100.0.

    Raises
    ------
    IndexError
        If real_wage is not a 2-D array with at least one month.
    """
    return (real_wage / real_wage[:, [0]]) * 100.0


def block_bootstrap_growth(real_wage, block=12, n_boot=2000, ci=0.95, seed=42):
    """Moving-block bootstrap for annualised regional real-wage growth and median gaps.

    Resamples moving blocks of monthly log changes using the same months for
    every region, annualises growth as (mean monthly log change * 12), and
    computes each region's gap relative to the median region in each resample.
    A region differs from the median if its gap interval excludes 0.

    Parameters
    ----------
    real_wage : array-like
        2-D array of positive real wages with shape (regions >= 2, months >= 2).
    block : int, optional
        Block length in months (default 12).
    n_boot : int, optional
        Number of bootstrap resamples (default 2000).
    ci : float, optional
        Confidence level between 0 and 1 (default 0.95).
    seed : int, optional
        Fixed random seed for reproducibility (default 42).

    Returns
    -------
    dict[str, np.ndarray]
        Dictionary with keys 'growth', 'ci_low', 'ci_high', 'gap_low', and
        'gap_high', each a 1-D array of length equal to the number of regions.

    Raises
    ------
    ValueError
        If there are fewer than 2 regions, any NaN or non-positive values,
        block < 1, or fewer monthly changes than one block.
    """
    real_wage = np.asarray(real_wage, dtype=float)
    if real_wage.ndim != 2 or real_wage.shape[0] < 2 or real_wage.shape[1] < 2:
        raise ValueError("real_wage must be 2-D with at least 2 regions and 2 months")
    if np.isnan(real_wage).any() or np.any(real_wage <= 0.0):
        raise ValueError("real_wage must contain only positive, non-NaN values")

    n_steps = real_wage.shape[1] - 1
    if block < 1 or n_steps < block:
        raise ValueError("block must be >= 1 and <= number of monthly changes")

    log_changes = np.diff(np.log(real_wage), axis=1)
    growth = log_changes.mean(axis=1) * 12.0

    rng = np.random.default_rng(seed)
    n_starts = n_steps - block + 1
    n_blocks = int(np.ceil(n_steps / block))
    offsets = np.arange(block)

    starts = rng.integers(0, n_starts, size=(n_boot, n_blocks))
    idx = (starts[:, :, None] + offsets[None, None, :]).reshape(n_boot, -1)[:, :n_steps]

    boot_growth = log_changes[:, idx].mean(axis=2) * 12.0
    boot_medians = np.median(boot_growth, axis=0, keepdims=True)
    boot_gaps = boot_growth - boot_medians

    alpha = (1.0 - ci) / 2.0
    pct = [alpha * 100.0, (1.0 - alpha) * 100.0]
    ci_low, ci_high = np.percentile(boot_growth, pct, axis=1)
    gap_low, gap_high = np.percentile(boot_gaps, pct, axis=1)

    return {
        "growth": growth,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "gap_low": gap_low,
        "gap_high": gap_high,
    }


def permutation_test_regional_spread(real_wage, n_perm=1000, seed=42):
    """Supplementary permutation test for regional real-wage growth spread.

    Supplementary test only: this test detects steady divergence across regions
    and can miss the step-then-erode pattern of minimum-wage series. Do not use
    it alone to claim regions do not differ; use block_bootstrap_growth as the
    primary Q2 test.

    Null hypothesis: monthly real-wage growth factors are exchangeable across
    regions within each month.

    Parameters
    ----------
    real_wage : array-like
        2-D array of real wages with shape (regions >= 2, months >= 2), no NaN.
    n_perm : int, optional
        Number of permutations (default 1000).
    seed : int, optional
        Fixed random seed for reproducibility (default 42).

    Returns
    -------
    tuple[float, float]
        (observed_spread, p_value), where observed_spread is the standard deviation
        of cumulative regional growth and p_value is (count + 1) / (n_perm + 1).

    Raises
    ------
    ValueError
        If real_wage is not 2-D, has fewer than 2 regions or 2 months, or contains NaN.
    """
    real_wage = np.asarray(real_wage, dtype=float)
    if real_wage.ndim != 2 or real_wage.shape[0] < 2 or real_wage.shape[1] < 2:
        raise ValueError("real_wage must be (regions >= 2, months >= 2)")
    if np.isnan(real_wage).any():
        raise ValueError("real_wage contains NaN")

    ratios = real_wage[:, 1:] / real_wage[:, :-1]
    obs_cum_growth = np.prod(ratios, axis=1) - 1.0
    observed_spread = float(np.std(obs_cum_growth))

    rng = np.random.default_rng(seed)
    n_regions, n_steps = ratios.shape
    perm_spreads = np.empty(n_perm, dtype=float)
    for i in range(n_perm):
        idx = np.argsort(rng.random((n_regions, n_steps)), axis=0)
        shuffled = np.take_along_axis(ratios, idx, axis=0)
        perm_cum = np.prod(shuffled, axis=1) - 1.0
        perm_spreads[i] = np.std(perm_cum)

    p_value = float((np.sum(perm_spreads >= observed_spread) + 1) / (n_perm + 1))
    return observed_spread, p_value