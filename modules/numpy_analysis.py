import numpy as np
from scipy.optimize import nnls


def compute_real_wage(wage, cpi):
    return wage / (cpi / 100.0)


def compute_cycle_erosion(real_wage, nominal_wage, order_ids):
    """Real-wage erosion per cycle for one region's 1-D timeline.

    A new cycle starts whenever the order id OR the nominal wage changes, so
    wage tranches inside one order are not mistaken for erosion.
    Returns (cycle_orders, erosion, complete); complete is False for the first
    cycle (it starts mid-cycle at the window start) and the last (still open).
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


def bootstrap_erosion_ci(erosions, n_boot=1000, ci=0.95, seed=42):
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
    """NNLS weights. group_cpi has shape (months, groups); all_items_cpi (months,)."""
    group_cpi = np.asarray(group_cpi, dtype=float)
    all_items_cpi = np.asarray(all_items_cpi, dtype=float)
    if group_cpi.ndim != 2 or all_items_cpi.shape != (group_cpi.shape[0],):
        raise ValueError("group_cpi must be (months, groups) and all_items_cpi (months,)")
    if np.isnan(group_cpi).any() or np.isnan(all_items_cpi).any():
        raise ValueError("CPI inputs contain NaN; cut the series to months with data first")

    weights, _ = nnls(group_cpi, all_items_cpi)
    return weights


def compute_group_attribution(weights, group_cpi_start, group_cpi_end):
    contributions = weights * (group_cpi_end - group_cpi_start)
    total = contributions.sum()
    if np.isclose(total, 0.0):
        return np.zeros_like(contributions)
    return contributions / total


def compute_growth_index(real_wage):
    return (real_wage / real_wage[:, [0]]) * 100.0


def permutation_test_regional_spread(real_wage, n_perm=1000, seed=42):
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