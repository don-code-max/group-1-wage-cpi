"""numpy_analysis module. See docs/data_contract.md for the shared table formats."""

import numpy as np
from scipy.optimize import nnls

def compute_real_wage(wage: np.ndarray, cpi: np.ndarray) -> np.ndarray:
    """
    Compute real wage in 2018 pesos for a (regions x months) array.
    Formula: wage / (cpi / 100)
    """
    return wage / (cpi / 100.0)


def compute_cycle_erosion(
    real_wage: np.ndarray, order_ids: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """
    Split a single region's 1D timeline into wage-order cycles and compute
    real-wage erosion per cycle: (real_wage_end / real_wage_start) - 1.
    """
    # Find indices where order_id changes from one month to the next
    change_idx = np.flatnonzero(order_ids[1:] != order_ids[:-1]) + 1

    # Start and end indices of every cycle
    starts = np.concatenate(([0], change_idx))
    ends = np.concatenate((change_idx - 1, [len(order_ids) - 1]))

    cycle_orders = order_ids[starts]
    erosion = (real_wage[ends] / real_wage[starts]) - 1.0
    return cycle_orders, erosion


def bootstrap_erosion_ci(
    erosions: np.ndarray,
    n_boot: int = 1000,
    ci: float = 0.95,
    seed: int = 42,
) -> tuple[float, float, float]:
    """
    Compute the mean erosion and a vectorised bootstrap confidence interval
    for a single region's cycle erosions using a fixed NumPy random seed.

    Returns:
        (mean_erosion, ci_low, ci_high)
    """
    rng = np.random.default_rng(seed)
    samples = rng.choice(erosions, size=(n_boot, len(erosions)), replace=True)
    boot_means = samples.mean(axis=1)

    alpha = (1.0 - ci) / 2.0
    ci_low, ci_high = np.percentile(boot_means, [alpha * 100.0, (1.0 - alpha) * 100.0])
    return float(erosions.mean()), float(ci_low), float(ci_high)

def estimate_group_weights(
    group_cpi: np.ndarray, all_items_cpi: np.ndarray
) -> np.ndarray:
    """
    Estimate non-negative commodity group weights using NNLS on the national
    all-items CPI index versus the commodity group indices.
    Note: Applying national weights to individual regions is an assumption.
    """
    weights, _ = nnls(group_cpi, all_items_cpi)
    return weights


def compute_group_attribution(
    weights: np.ndarray,
    group_cpi_start: np.ndarray,
    group_cpi_end: np.ndarray,
) -> np.ndarray:
    """
    Compute each commodity group's share of total CPI change over a period.
    Contribution = weight * (end_index - start_index), normalized to shares summing to 1.
    """
    contributions = weights * (group_cpi_end - group_cpi_start)
    total = contributions.sum()
    if np.isclose(total, 0.0):
        return np.zeros_like(contributions)
    return contributions / total

def compute_growth_index(real_wage: np.ndarray) -> np.ndarray:
    """
    Compute the real-wage growth index (month 0 = 100) for a (regions x months) array.
    """
    return (real_wage / real_wage[:, [0]]) * 100.0


def permutation_test_regional_spread(
    real_wage: np.ndarray,
    n_perm: int = 1000,
    seed: int = 42,
) -> tuple[float, float]:
    """
    Permutation test for whether regional real-wage growth differs by more than chance.

    Null hypothesis: Monthly real-wage growth factors are exchangeable across regions
    within each month (i.e., differences in cumulative regional growth are due to chance).

    Returns:
        (observed_spread, p_value)
    """
    # Monthly growth ratios: shape (regions, months - 1)
    ratios = real_wage[:, 1:] / real_wage[:, :-1]

    # Observed cumulative growth per region and its spread (std dev)
    obs_cum_growth = np.prod(ratios, axis=1) - 1.0
    observed_spread = float(np.std(obs_cum_growth))

    rng = np.random.default_rng(seed)
    n_regions, n_steps = ratios.shape
    perm_spreads = np.empty(n_perm, dtype=float)

    for i in range(n_perm):
        # Shuffle region labels independently within each month
        idx = np.argsort(rng.random((n_regions, n_steps)), axis=0)
        shuffled = np.take_along_axis(ratios, idx, axis=0)
        perm_cum = np.prod(shuffled, axis=1) - 1.0
        perm_spreads[i] = np.std(perm_cum)

    p_value = float(np.mean(perm_spreads >= observed_spread))
    return observed_spread, p_value